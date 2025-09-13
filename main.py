import json
import os
import argparse
from analyzer import analyze_pid
from exporter import save_to_csv, save_to_xml
from database import setup_database, save_to_db
from postprocessing import postprocess_pid_data

def main():
    """
    Main function to run the P&ID Digitizer application with comprehensive data storage.
    """
   
    parser = argparse.ArgumentParser(description="Digitize P&ID diagrams using AI with comprehensive data storage.")
    parser.add_argument("filename", type=str, help="The name of the P&ID image file located in the data/input_pids/ folder.")
    parser.add_argument("--save-db", action="store_true", help="Save results to database")
    parser.add_argument("--save-xml", action="store_true", help="Save results as XML")
    parser.add_argument("--save-csv", action="store_true", help="Save results as CSV")
    parser.add_argument("--save-json", action="store_true", help="Save results as JSON")
    
    args = parser.parse_args()
    input_filename = args.filename

    # Setup database if needed
    if args.save_db:
        setup_database()

    # Define paths
    input_path = os.path.join("data", "input_pids", input_filename)
    json_output_dir = os.path.join("data", "output_json")
    csv_output_dir = os.path.join("data", "output_csv")
    xml_output_dir = os.path.join("data", "output_xml")
    temp_output_dir = os.path.join("temp_outputs")

    # Create output directories
    os.makedirs(json_output_dir, exist_ok=True)
    os.makedirs(csv_output_dir, exist_ok=True)
    os.makedirs(xml_output_dir, exist_ok=True)
    os.makedirs(temp_output_dir, exist_ok=True)
    
    # Check if input file exists
    if not os.path.exists(input_path):
        print(f"❌ Error: Input file not found at {input_path}")
        return

    print(f"🔍 Analyzing P&ID: {input_filename}")
    print(f"📁 Input path: {input_path}")

    # Analyze the P&ID
    extracted_data = analyze_pid(input_path)

    if extracted_data:
        base_filename = os.path.splitext(input_filename)[0]
        
        # Post-process the data
        processed_data = postprocess_pid_data(extracted_data)
        
        print(f"✅ Analysis completed successfully!")
        print(f"📊 Found {sum(len(v) for k, v in processed_data.items() if isinstance(v, list))} components")
        
        # Save to database if requested
        if args.save_db:
            print("💾 Saving to database...")
            save_to_db(processed_data, input_filename)
        
        # Save as JSON (default behavior)
        if args.save_json or not any([args.save_db, args.save_xml, args.save_csv]):
            json_output_path = os.path.join(json_output_dir, f"{base_filename}.json")
            with open(json_output_path, "w") as f:
                json.dump(processed_data, f, indent=2)
            print(f"📄 JSON results saved to {json_output_path}")
            
            # Also save to temp_outputs for immediate access
            temp_json_path = os.path.join(temp_output_dir, f"{base_filename}.json")
            with open(temp_json_path, "w") as f:
                json.dump(processed_data, f, indent=2)
            print(f"📄 Temporary JSON saved to {temp_json_path}")

        # Save as CSV if requested
        if args.save_csv:
            print("📊 Saving as CSV...")
            save_to_csv(processed_data, csv_output_dir, base_filename)
        
        # Save as XML if requested
        if args.save_xml:
            print("📦 Saving as XML...")
            xml_output_path = os.path.join(xml_output_dir, f"{base_filename}.xml")
            save_to_xml(processed_data, xml_output_path)
        
        print(f"\n🎉 Processing complete for {input_filename}")
        print(f"📁 Results saved in:")
        if args.save_json or not any([args.save_db, args.save_xml, args.save_csv]):
            print(f"   - JSON: {json_output_dir}")
        if args.save_csv:
            print(f"   - CSV: {csv_output_dir}")
        if args.save_xml:
            print(f"   - XML: {xml_output_dir}")
        if args.save_db:
            print(f"   - Database: data/pid_database.db")
            
    else:
        print("❌ Analysis failed - no data extracted")

if __name__ == "__main__":
    main()