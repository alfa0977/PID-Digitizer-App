import streamlit as st
import os
import pandas as pd
import json
import streamlit.components.v1 as components
from jsonschema import validate, ValidationError
from analyzer import analyze_pid
from schema import PID_SCHEMA_V2 as PID_SCHEMA
from visualizer import draw_bounding_boxes
from intelligence_builder import build_knowledge_graph_from_tables, export_graph_as_pdf
from interactive_canvas import InteractiveCanvas
from postprocessing import postprocess_pid_data
from exporter import save_to_xml, save_to_csv
from database import setup_database, save_to_db, get_analysis_history, get_components_by_image
import xml.etree.ElementTree as ET
from xml.dom import minidom
import uuid
from pathlib import Path
import logging

# Configuration
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def validate_uploaded_file(uploaded_file) -> tuple:
    """Validate uploaded file meets requirements."""
    if uploaded_file.size > MAX_FILE_SIZE:
        return False, f"File too large. Max size: {MAX_FILE_SIZE // (1024*1024)}MB"
    
    ext = uploaded_file.name.split('.')[-1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"Invalid format. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
    
    return True, ""


def create_xml_string(data):
    """
    Creates a formatted XML string from the data for download.
    """
    root = ET.Element("PIDModel")
    root.set("standard", "ISA-5.1") 
    
    # Handle metadata
    metadata = data.get("metadata", {})
    if metadata:
        meta_element = ET.SubElement(root, "Metadata")
        display_object = metadata[0] if isinstance(metadata, list) and metadata else metadata if isinstance(metadata, dict) else None
        if display_object:
            for key, value in display_object.items():
                tag_name = key.replace("_", " ").title().replace(" ", "")
                child = ET.SubElement(meta_element, tag_name)
                child.text = str(value)
    
    # Handle other categories
    for category_name, items in data.items():
        if category_name == "metadata" or not isinstance(items, list):
            continue
        
        category_element = ET.SubElement(root, f"{category_name.capitalize()}List")
        
        for item in items:
            item_element = ET.SubElement(category_element, category_name.capitalize())
            
            for key, value in item.items():
                if key == "bounding_box" and isinstance(value, list):
                    bbox_el = ET.SubElement(item_element, "BoundingBox")
                    bbox_el.set("x1", str(value[0]))
                    bbox_el.set("y1", str(value[1]))
                    bbox_el.set("x2", str(value[2]))
                    bbox_el.set("y2", str(value[3]))
                else:
                    tag_name = key.replace("_", " ").title().replace(" ", "")
                    child = ET.SubElement(item_element, tag_name)
                    child.text = str(value)
    
    xml_str = ET.tostring(root, 'utf-8')
    parsed_str = minidom.parseString(xml_str)
    pretty_xml_str = parsed_str.toprettyxml(indent="  ")
    
    return pretty_xml_str

def create_complete_csv(data):
    """
    Creates a comprehensive CSV string with all data categories combined.
    """
    all_rows = []
    
    # Add metadata as first row
    if "metadata" in data and data["metadata"]:
        metadata_content = data["metadata"]
        display_object = metadata_content[0] if isinstance(metadata_content, list) and metadata_content else metadata_content if isinstance(metadata_content, dict) else None
        if display_object:
            row = {"Category": "Metadata", "Type": "Metadata"}
            row.update(display_object)
            all_rows.append(row)
    
    # Add all other categories
    category_mapping = {
        "equipment": "Equipment",
        "instrumentation": "Instrumentation",
        "lines": "Piping Lines",
        "valves": "Valves",
        "junctions": "Junctions",
        "control_relationships": "Control Relationships",
        "annotations": "Annotations",
        "safety_devices": "Safety Devices",
        "unrecognized_symbols": "Unrecognized Symbols"
    }
    
    for category_key, category_label in category_mapping.items():
        if category_key in data and data[category_key]:
            for item in data[category_key]:
                row = {"Category": category_label}
                row.update(item)
                all_rows.append(row)
    
    if all_rows:
        df = pd.DataFrame(all_rows)
        return df.to_csv(index=False)
    else:
        return "Category,Type\nNo data available"

st.set_page_config(page_title="P&ID to Digital Intelligence", layout="wide")

# Force reload - XML download functionality added

if "extracted_data" not in st.session_state:
    st.session_state.extracted_data = None
if "uploaded_file_name" not in st.session_state:
    st.session_state.uploaded_file_name = None

st.title("P&ID >>> Digital Intelligence")
st.write(
    "Upload any P&ID (CAD, scanned, or hand-drawn) to generate a structured data model "
    "and an interactive process flow graph."
)

uploaded_file = st.file_uploader("Choose a P&ID image file", type=["png", "jpg", "jpeg"])

if uploaded_file is not None:
    # Validate uploaded file
    is_valid, error_msg = validate_uploaded_file(uploaded_file)
    if not is_valid:
        st.error(f"❌ {error_msg}")
        st.stop()
   
    if uploaded_file.name != st.session_state.uploaded_file_name:
        st.session_state.extracted_data = None
        st.session_state.uploaded_file_name = uploaded_file.name

    col1, col2, _ = st.columns([1, 1, 3])
    with col1:
        if st.button("Analyze P&ID", use_container_width=True):
            temp_dir = "temp_uploads"
            os.makedirs(temp_dir, exist_ok=True)
            # Security fix: Use safe filename to prevent path traversal
            safe_filename = f"{uuid.uuid4().hex}_{Path(uploaded_file.name).name}"
            temp_path = os.path.join(temp_dir, safe_filename)

            with open(temp_path, "wb") as f:
                f.write(uploaded_file.getbuffer())

            with st.spinner("Analyzing the P&ID image..."):
                try:
                    raw_data = analyze_pid(temp_path)

                    if raw_data:
                        
                        data = postprocess_pid_data(raw_data)
                        
                      
                        validate(instance=data, schema=PID_SCHEMA)
                        st.session_state.extracted_data = data
                        
                        # Save to database and files
                        try:
                            # Setup database if not exists
                            setup_database()
                            
                            # Save to database
                            save_to_db(data, uploaded_file.name)
                            
                            # Save to JSON file
                            json_output_dir = "data/output_json"
                            os.makedirs(json_output_dir, exist_ok=True)
                            base_filename = os.path.splitext(uploaded_file.name)[0]
                            json_path = os.path.join(json_output_dir, f"{base_filename}.json")
                            with open(json_path, "w") as f:
                                json.dump(data, f, indent=2)
                            
                            # Save to temp_outputs for immediate access
                            temp_output_dir = "temp_outputs"
                            os.makedirs(temp_output_dir, exist_ok=True)
                            temp_json_path = os.path.join(temp_output_dir, f"{base_filename}.json")
                            with open(temp_json_path, "w") as f:
                                json.dump(data, f, indent=2)
                            
                            st.success("✅ Analysis Complete, Standardized & Schema Validated!")
                            st.info(f"💾 Data saved to database and files: {json_path}")
                            
                        except Exception as storage_error:
                            st.warning(f"⚠️ Analysis completed but storage failed: {storage_error}")
                            st.success("✅ Analysis Complete, Standardized & Schema Validated!")
                    else:
                        st.error("****** Analysis failed. AI returned no data.")

                except ValidationError as e:
                    st.session_state.extracted_data = None
                    logger.error(f"Schema validation error: {e.message}")
                    st.error(f"****** Schema Validation Error: {e.message}")
                    st.subheader("Invalid Data (after postprocessing):")
                    st.json(data if 'data' in locals() else raw_data) 

                except Exception as e:
                    st.session_state.extracted_data = None
                    logger.exception("Unexpected error during analysis")
                    # Provide more specific error messages
                    error_str = str(e).lower()
                    if "quota" in error_str:
                        st.error("API quota exceeded. Please try again later.")
                    elif "authentication" in error_str or "credential" in error_str:
                        st.error("Authentication failed. Check your Google Cloud credentials.")
                    elif "permission" in error_str:
                        st.error("Permission denied. Verify your service account has Vertex AI access.")
                    else:
                        st.error(f"****** An unexpected error occurred: {type(e).__name__}")

                finally:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)

    with col2:
        if st.session_state.extracted_data and st.button("Clear Results", use_container_width=True):
            st.session_state.extracted_data = None
            st.rerun()


if st.session_state.extracted_data:
    data = st.session_state.extracted_data

    st.write("---")
    st.header("Visual AI Detections")

    vis_col1, vis_col2 = st.columns(2)
    with vis_col1:
        st.subheader("Original Image")
        st.image(uploaded_file, caption="Original P&ID", use_container_width=True)

    with vis_col2:
        st.subheader("AI Detections")
        annotated_image_path = draw_bounding_boxes(uploaded_file, data)
        if annotated_image_path:
            st.image(
                annotated_image_path,
                caption="P&ID with AI Detections",
                use_container_width=True,
            )
            os.remove(annotated_image_path)

  
    st.write("---")
    st.header("Analysis Results")
    
    # Download All Data section
    st.subheader("📥 Download Complete Dataset")
    download_col1, download_col2, download_col3 = st.columns(3)
    with download_col1:
        complete_json = json.dumps(data, indent=4).encode("utf-8")
        st.download_button("📄 Download Complete Dataset as JSON", complete_json, f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_complete_dataset.json", "application/json", key="complete_json", use_container_width=True)
    with download_col2:
        # Create a comprehensive CSV with all data
        all_data_csv = create_complete_csv(data)
        st.download_button("📊 Download Complete Dataset as CSV", all_data_csv.encode("utf-8"), f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_complete_dataset.csv", "text/csv", key="complete_csv", use_container_width=True)
    with download_col3:
        try:
            complete_xml = create_xml_string(data)
            st.download_button("📋 Download Complete Dataset as XML", complete_xml.encode("utf-8"), f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_complete_dataset.xml", "application/xml", key="complete_xml", use_container_width=True)
        except Exception as e:
            st.error(f"Complete dataset XML generation failed: {e}")
            st.download_button("📋 Download Complete Dataset as XML (Error)", "XML generation failed".encode("utf-8"), f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_complete_dataset.xml", "application/xml", key="complete_xml", use_container_width=True, disabled=True)
    
    st.write("---")
    tab1, tab2, tab3 = st.tabs(["📊 Detailed Data Tables", "🌐 Interactive Knowledge Graph", "💾 Data Management"])

   
    with tab1:
        # Metadata
        if "metadata" in data and data["metadata"]:
            st.subheader("Metadata")
          
            metadata_content = data["metadata"]
            display_object = metadata_content[0] if isinstance(metadata_content, list) and metadata_content else metadata_content if isinstance(metadata_content, dict) else None
            if display_object:
                st.json(display_object)
                
                # Download buttons for metadata
                meta_col1, meta_col2, meta_col3 = st.columns(3)
                with meta_col1:
                    json_string_meta = json.dumps(display_object, indent=4).encode("utf-8")
                    st.download_button("Download Metadata as JSON", json_string_meta, f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_metadata.json", "application/json", key="json_meta", use_container_width=True)
                with meta_col2:
                    csv_meta = pd.DataFrame([display_object]).to_csv(index=False).encode("utf-8")
                    st.download_button("Download Metadata as CSV", csv_meta, f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_metadata.csv", "text/csv", key="csv_meta", use_container_width=True)
                with meta_col3:
                    try:
                        xml_meta_data = {"metadata": [display_object]}
                        xml_string_meta = create_xml_string(xml_meta_data)
                        st.download_button("Download Metadata as XML", xml_string_meta.encode("utf-8"), f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_metadata.xml", "application/xml", key="xml_meta", use_container_width=True)
                    except Exception as e:
                        st.error(f"Metadata XML generation failed: {e}")
                        st.download_button("Download Metadata as XML (Error)", "XML generation failed".encode("utf-8"), f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_metadata.xml", "application/xml", key="xml_meta", use_container_width=True, disabled=True)
            st.write("---")

        # tables
        category_mapping = {
            "equipment": "Equipment",
            "instrumentation": "Instrumentation",
            "lines": "Piping Lines",
            "valves": "Valves",
            "junctions": "Junctions",
            "control_relationships": "Control Relationships",
            "annotations": "Annotations",
            "safety_devices": "Safety Devices",
            "unrecognized_symbols": "Unrecognized Symbols"
        }
        for key, label in category_mapping.items():
            if key in data and data[key]:
                st.subheader(f"Detected {label}")
                if isinstance(data[key], list):
                    df = pd.DataFrame(data[key])
                    st.dataframe(df, use_container_width=True)
                     
                    btn_col1, btn_col2, btn_col3 = st.columns(3)
                    with btn_col1:
                        csv = df.to_csv(index=False).encode("utf-8")
                        st.download_button(f"Download {label} as CSV", csv, f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_{key}.csv", "text/csv", key=f"csv_{key}", use_container_width=True)
                    with btn_col2:
                        json_string = json.dumps(data[key], indent=4).encode("utf-8")
                        st.download_button(f"Download {label} as JSON", json_string, f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_{key}.json", "application/json", key=f"json_{key}", use_container_width=True)
                    with btn_col3:
                        # Create XML for this specific category
                        try:
                            xml_data = {key: data[key]}
                            xml_string = create_xml_string(xml_data)
                            st.download_button(f"Download {label} as XML", xml_string.encode("utf-8"), f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_{key}.xml", "application/xml", key=f"xml_{key}", use_container_width=True)
                        except Exception as e:
                            st.error(f"XML generation failed: {e}")
                            st.download_button(f"Download {label} as XML (Error)", "XML generation failed".encode("utf-8"), f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_{key}.xml", "application/xml", key=f"xml_{key}", use_container_width=True, disabled=True)
                    st.write("---")


    with tab2:
        st.info("🎨 Interactive Canvas: Add components, draw connections, and export your complete P&ID design.")
        
        # Initialize interactive canvas
        canvas = InteractiveCanvas()
        canvas.initialize_session_state()
        
        # Always try to load saved design
        canvas.auto_load_saved_design()
        
        # Force save current state if we have components
        if st.session_state.canvas_components:
            canvas._save_canvas_design()
        
        # Create layout with sidebar and main canvas
        col1, col2 = st.columns([1, 4])
        
        with col1:
            canvas.render_component_palette()
        
        with col2:
            # Canvas mode selection
            canvas_mode = st.radio(
                "Canvas Mode",
                ["design", "view"],
                format_func=lambda x: "🎨 Design Mode" if x == "design" else "👁️ View Mode",
                horizontal=True,
                key="canvas_mode_radio"
            )
            st.session_state.canvas_mode = canvas_mode
            
            if canvas_mode == "design":
                st.info("💡 Use the component palette to add components and the line tool to draw connections.")
                canvas.render_canvas(data)
            else:
                st.info("📊 View mode shows the final integrated design.")
                # Render the integrated graph with both AI and user components
                canvas_data = canvas.get_canvas_data()
                graph_path = build_knowledge_graph_from_tables(data, canvas_data)
                if graph_path and os.path.exists(graph_path):
                    with open(graph_path, "r", encoding="utf-8") as f:
                        source_code = f.read()
                        components.html(source_code, height=800, scrolling=True)
                    os.remove(graph_path)
                else:
                    st.warning("Could not generate an interactive graph from the extracted data.")
        
        # PDF Export Section
        st.write("---")
        st.subheader("📄 PDF Export")
        st.info("The PDF will include both AI-detected components and your custom additions from the canvas.")
        
        # Input fields for PDF metadata
        col1, col2 = st.columns(2)
        with col1:
            drawing_name = st.text_input("Drawing Name", value="P&ID Process Flow Diagram", help="This will appear as the main title on the PDF")
            drawing_number = st.text_input("Drawing Number", value="None", help="Drawing number for the PDF")
        with col2:
            system_number = st.text_input("System Number", value="None", help="System number for the PDF")
            revision = st.text_input("Revision", value="None", help="Revision number for the PDF")
        
        # PDF Export button
        if st.button("📄 Generate PDF with Canvas Design", use_container_width=True):
            try:
                # Get canvas data
                canvas_data = canvas.get_canvas_data()
                
                pdf_path = export_graph_as_pdf(
                    data, 
                    f"temp_uploads/{os.path.splitext(st.session_state.uploaded_file_name)[0]}_complete_design.pdf",
                    drawing_name=drawing_name,
                    drawing_number=drawing_number,
                    system_number=system_number,
                    revision=revision,
                    canvas_data=canvas_data
                )
                if pdf_path and os.path.exists(pdf_path):
                    with open(pdf_path, "rb") as pdf_file:
                        pdf_data = pdf_file.read()
                    st.download_button(
                        "📥 Download Complete P&ID Design",
                        pdf_data,
                        f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_complete_design.pdf",
                        "application/pdf",
                        use_container_width=True
                    )
                    os.remove(pdf_path)
                else:
                    st.error("Failed to generate PDF export")
            except Exception as e:
                st.error(f"PDF export failed: {str(e)}")

    # Data Management Tab
    with tab3:
        st.header("💾 Data Management & Storage")
        st.info("Manage your analysis history, view stored data, and export in various formats.")
        
        # Database Management Section
        st.subheader("🗄️ Database Management")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("📊 View Analysis History", use_container_width=True):
                try:
                    history = get_analysis_history()
                    if history:
                        st.subheader("Analysis History")
                        history_df = pd.DataFrame(history, columns=[
                            "Source Image", "Analysis Date", "Total Components", "Status", "Notes"
                        ])
                        st.dataframe(history_df, use_container_width=True)
                    else:
                        st.info("No analysis history found in database.")
                except Exception as e:
                    st.error(f"Failed to retrieve analysis history: {e}")
        
        with col2:
            if st.button("🔍 View Current Analysis Data", use_container_width=True):
                try:
                    if st.session_state.uploaded_file_name:
                        components = get_components_by_image(st.session_state.uploaded_file_name)
                        
                        st.subheader(f"Components for: {st.session_state.uploaded_file_name}")
                        
                        for category, items in components.items():
                            if items:
                                st.write(f"**{category.title()}**: {len(items)} items")
                                if len(items) > 0:
                                    # Convert to DataFrame for display
                                    df = pd.DataFrame(items)
                                    st.dataframe(df.head(5), use_container_width=True)
                                    if len(items) > 5:
                                        st.write(f"... and {len(items) - 5} more items")
                    else:
                        st.info("No current analysis data available.")
                except Exception as e:
                    st.error(f"Failed to retrieve component data: {e}")
        
        st.write("---")
        
        # File Management Section
        st.subheader("📁 File Management")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.write("**JSON Files**")
            json_files = []
            if os.path.exists("data/output_json"):
                json_files = [f for f in os.listdir("data/output_json") if f.endswith('.json')]
            
            if json_files:
                selected_json = st.selectbox("Select JSON file:", json_files)
                if selected_json:
                    json_path = os.path.join("data/output_json", selected_json)
                    with open(json_path, 'r') as f:
                        json_data = json.load(f)
                    
                    st.download_button(
                        "📥 Download JSON",
                        json.dumps(json_data, indent=2),
                        selected_json,
                        "application/json",
                        use_container_width=True
                    )
            else:
                st.info("No JSON files found")
        
        with col2:
            st.write("**Temporary Files**")
            temp_files = []
            if os.path.exists("temp_outputs"):
                temp_files = [f for f in os.listdir("temp_outputs") if f.endswith('.json')]
            
            if temp_files:
                selected_temp = st.selectbox("Select temp file:", temp_files)
                if selected_temp:
                    temp_path = os.path.join("temp_outputs", selected_temp)
                    with open(temp_path, 'r') as f:
                        temp_data = json.load(f)
                    
                    st.download_button(
                        "📥 Download Temp File",
                        json.dumps(temp_data, indent=2),
                        selected_temp,
                        "application/json",
                        use_container_width=True
                    )
            else:
                st.info("No temporary files found")
        
        with col3:
            st.write("**Database Status**")
            db_path = "data/pid_database.db"
            if os.path.exists(db_path):
                db_size = os.path.getsize(db_path)
                st.success(f"✅ Database exists ({db_size:,} bytes)")
                
                if st.button("🗑️ Clear Database", use_container_width=True):
                    try:
                        os.remove(db_path)
                        st.success("Database cleared successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to clear database: {e}")
            else:
                st.info("No database found")
        
        st.write("---")
        
        # Export Options Section
        st.subheader("📤 Advanced Export Options")
        
        if st.session_state.extracted_data:
            export_col1, export_col2 = st.columns(2)
            
            with export_col1:
                if st.button("💾 Export to CSV Files", use_container_width=True):
                    try:
                        base_filename = os.path.splitext(st.session_state.uploaded_file_name)[0]
                        csv_output_dir = "data/output_csv"
                        os.makedirs(csv_output_dir, exist_ok=True)
                        
                        save_to_csv(st.session_state.extracted_data, csv_output_dir, base_filename)
                        st.success(f"✅ CSV files exported to {csv_output_dir}")
                    except Exception as e:
                        st.error(f"CSV export failed: {e}")
            
            with export_col2:
                if st.button("📦 Export to XML File", use_container_width=True):
                    try:
                        base_filename = os.path.splitext(st.session_state.uploaded_file_name)[0]
                        xml_output_dir = "data/output_xml"
                        os.makedirs(xml_output_dir, exist_ok=True)
                        xml_path = os.path.join(xml_output_dir, f"{base_filename}.xml")
                        
                        save_to_xml(st.session_state.extracted_data, xml_path)
                        st.success(f"✅ XML file exported to {xml_path}")
                    except Exception as e:
                        st.error(f"XML export failed: {e}")
        else:
            st.info("No analysis data available for export")


#1st testing
# # app.py
# import streamlit as st
# import os
# import pandas as pd
# import json
# import streamlit.components.v1 as components
# from jsonschema import validate, ValidationError

# # Local module imports
# from analyzer import analyze_pid
# from schema import PID_SCHEMA_V2 as PID_SCHEMA
# from visualizer import draw_bounding_boxes
# from intelligence_builder import build_knowledge_graph_from_tables

# # --- App Configuration & State Initialization ---
# st.set_page_config(page_title="P&ID Digital Intelligence Platform", layout="wide")

# if "extracted_data" not in st.session_state:
#     st.session_state.extracted_data = None
# if "uploaded_file_name" not in st.session_state:
#     st.session_state.uploaded_file_name = None

# # --- UI Header ---
# st.title("P&ID Digital Intelligence Platform 🚀")
# st.write(
#     "Upload any P&ID (CAD, scanned, or hand-drawn) to generate a structured data model "
#     "and an interactive process flow graph."
# )

# uploaded_file = st.file_uploader("Choose a P&ID image file", type=["png", "jpg", "jpeg"])

# if uploaded_file is not None:
#     # Reset stored data when a new file is uploaded
#     if uploaded_file.name != st.session_state.uploaded_file_name:
#         st.session_state.extracted_data = None
#         st.session_state.uploaded_file_name = uploaded_file.name

#     # Analysis and Clear buttons
#     col1, col2, _ = st.columns([1, 1, 3])
#     with col1:
#         if st.button("Analyze P&ID", use_container_width=True):
#             temp_dir = "temp_uploads"
#             os.makedirs(temp_dir, exist_ok=True)
#             temp_path = os.path.join(temp_dir, uploaded_file.name)

#             # Save uploaded file temporarily
#             with open(temp_path, "wb") as f:
#                 f.write(uploaded_file.getbuffer())

#             with st.spinner("🧠 AI is performing detailed analysis, please wait..."):
#                 try:
#                     data = analyze_pid(temp_path)

#                     if data:
#                         # Validate JSON against schema
#                         validate(instance=data, schema=PID_SCHEMA)
#                         st.session_state.extracted_data = data
#                         st.success("✅ Analysis Complete & Schema Validated!")
#                     else:
#                         st.error("❌ Analysis failed. AI returned no data.")

#                 except ValidationError as e:
#                     st.session_state.extracted_data = None
#                     st.error(f"❌ Schema Validation Error: {e.message}")
#                     st.json(data)

#                 except Exception as e:
#                     st.session_state.extracted_data = None
#                     st.error(f"⚠️ An error occurred: {e}")

#                 finally:
#                     if os.path.exists(temp_path):
#                         os.remove(temp_path)

#     with col2:
#         if st.session_state.extracted_data and st.button(
#             "Clear Results", use_container_width=True
#         ):
#             st.session_state.extracted_data = None
#             st.rerun()

# # --- Display Results if Data Exists ---
# if st.session_state.extracted_data:
#     data = st.session_state.extracted_data

#     # --- Visual Detections Section ---
#     st.write("---")
#     st.header("Visual AI Detections")

#     col1, col2 = st.columns(2)
#     with col1:
#         st.subheader("Original Image")
#         st.image(uploaded_file, caption="Original P&ID", use_container_width=True)

#     with col2:
#         st.subheader("AI Detections")
#         annotated_image_path = draw_bounding_boxes(uploaded_file, data)
#         if annotated_image_path:
#             st.image(
#                 annotated_image_path,
#                 caption="P&ID with AI Detections",
#                 use_container_width=True,
#             )
#             os.remove(annotated_image_path)

#     # --- Data and Graph Tabs Section ---
#     st.write("---")
#     st.header("Analysis Results")
#     tab1, tab2 = st.tabs(["📄 Detailed Data Tables", "🌐 Interactive Knowledge Graph"])

#     # --- Tab 1: Data Tables ---
#     with tab1:
#         # Handle Metadata
#         if "metadata" in data and data["metadata"]:
#             st.subheader("Metadata")
#             metadata_content = data["metadata"]

#             display_object = (
#                 metadata_content[0]
#                 if isinstance(metadata_content, list) and metadata_content
#                 else metadata_content
#                 if isinstance(metadata_content, dict)
#                 else None
#             )

#             if display_object:
#                 st.json(display_object)
#                 json_string_meta = json.dumps(display_object, indent=4).encode("utf-8")
#                 st.download_button(
#                     "Download Metadata as JSON",
#                     json_string_meta,
#                     f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_metadata.json",
#                     "application/json",
#                     key="json_meta",
#                 )
#             st.write("---")

#         # Handle all other categories
#         table_categories = [
#             cat for cat in data if cat != "metadata" and data[cat]
#         ]
#         for category in table_categories:
#             st.subheader(f"Detected {category.capitalize()}")

#             if isinstance(data[category], list):
#                 display_data = []
#                 for item in data[category]:
#                     item_copy = item.copy()
#                     # Keep bounding box in output but stringify for display
#                     if "bounding_box" in item_copy:
#                         item_copy["bounding_box"] = str(item_copy["bounding_box"])
#                     display_data.append(item_copy)

#                 if display_data:
#                     df = pd.DataFrame(display_data)
#                     st.dataframe(df)

#                     # Download options
#                     btn_col1, btn_col2 = st.columns(2)
#                     with btn_col1:
#                         csv = df.to_csv(index=False).encode("utf-8")
#                         st.download_button(
#                             f"Download {category} as CSV",
#                             csv,
#                             f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_{category}.csv",
#                             "text/csv",
#                             key=f"csv_{category}",
#                             use_container_width=True,
#                         )
#                     with btn_col2:
#                         json_string = json.dumps(display_data, indent=4).encode("utf-8")
#                         st.download_button(
#                             f"Download {category} as JSON",
#                             json_string,
#                             f"{os.path.splitext(st.session_state.uploaded_file_name)[0]}_{category}.json",
#                             "application/json",
#                             key=f"json_{category}",
#                             use_container_width=True,
#                         )
#                     st.write("---")

#     # --- Tab 2: Interactive Graph ---
#     with tab2:
#         st.info(
#             "You can drag nodes, zoom, and hover over components to see their details."
#         )
#         graph_path = build_knowledge_graph_from_tables(data)
#         if graph_path and os.path.exists(graph_path):
#             with open(graph_path, "r", encoding="utf-8") as f:
#                 source_code = f.read()
#                 components.html(source_code, height=800, scrolling=True)
#             os.remove(graph_path)
#         else:
#             st.warning(
#                 "⚠️ Could not generate an interactive graph from the extracted data."
#             )
