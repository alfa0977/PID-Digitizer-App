from pyvis.network import Network
import os
import json
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.backends.backend_pdf import PdfPages
import networkx as nx

def build_knowledge_graph_from_tables(data, canvas_data=None):
    """
    Builds an interactive knowledge graph from the category-based AI data,
    using bounding box coordinates for proper positioning.
    Includes user-added components from canvas if provided.
    """
    net = Network(height="800px", width="100%", bgcolor="#f0f2f6", font_color="black", notebook=True, cdn_resources='in_line', directed=True)
    
    # Use fixed layout with physics disabled for precise positioning
    net.set_options("""
    var options = {
      "layout": {
        "improvedLayout": false
      },
      "physics": {
        "enabled": false
      },
      "interaction": {
        "dragNodes": true,
        "dragView": true,
        "zoomView": true
      },
      "edges": {
        "font": {
          "size": 0,
          "color": "transparent"
        },
        "labelHighlightBold": false
      },
      "nodes": {
        "font": {
          "size": 12,
          "color": "black"
        }
      }
    }
    """)

    # Category properties with enhanced styling
    category_properties = {
        "Equipment": {"color": "#3498db", "shape": "box", "size": 25, "borderWidth": 2},
        "Instrumentation": {"color": "#f1c40f", "shape": "ellipse", "size": 20, "borderWidth": 2},
        "Valves": {"color": "#2ecc71", "shape": "triangle", "size": 18, "borderWidth": 2},
        "Lines": {"color": "#e74c3c", "shape": "dot", "size": 8, "borderWidth": 1},
        "Junctions": {"color": "#9b59b6", "shape": "diamond", "size": 15, "borderWidth": 2},
        "Safety Devices": {"color": "#e67e22", "shape": "star", "size": 20, "borderWidth": 2},
    }

    # Store all nodes with their positions for edge calculation
    node_positions = {}

    def add_nodes_from_category(category_name, category_key):
        if category_key in data and data[category_key]:
            props = category_properties.get(category_name, {"color": "#95a5a6", "shape": "dot", "size": 15})
            for item in data[category_key]:
                tag = item.get('tag') or item.get('label') or item.get('junction_id')
                if not tag:
                    continue
                    
                # Skip if node already exists
                if tag in net.get_nodes():
                    continue
                    
                # Get bounding box coordinates
                bbox = item.get('bounding_box')
                if bbox and len(bbox) == 4:
                    # Convert normalized coordinates (0-1000) to network coordinates
                    # Center the node at the bounding box center
                    x1, y1, x2, y2 = bbox
                    center_x = (x1 + x2) / 2
                    center_y = (y1 + y2) / 2
                    
                    # Scale coordinates to fit network view (0-1000 -> 0-800)
                    pos_x = (center_x / 1000) * 800
                    pos_y = (center_y / 1000) * 600
                    
                    node_positions[tag] = (pos_x, pos_y)
                else:
                    # Fallback positioning for nodes without bounding boxes
                    pos_x = 400 + len(net.get_nodes()) * 50
                    pos_y = 300 + (len(net.get_nodes()) % 3) * 100
                    node_positions[tag] = (pos_x, pos_y)
                
                # Create detailed title
                title = f"<b>Tag:</b> {tag}<br><b>Category:</b> {category_name}<br>"
                for key, value in item.items():
                    if key not in ['tag', 'bounding_box', 'label', 'junction_id']:
                        title += f"<b>{key.replace('_', ' ').capitalize()}:</b> {value}<br>"
                
                # Create better label - prefer description/type over tag
                display_label = item.get('description') or item.get('type') or tag
                
                # Add node with position
                net.add_node(tag, 
                           label=display_label, 
                           title=title, 
                           x=node_positions[tag][0],
                           y=node_positions[tag][1],
                           **props)
    
    # Add nodes from all categories
    add_nodes_from_category("Equipment", "equipment")
    add_nodes_from_category("Instrumentation", "instrumentation")
    add_nodes_from_category("Valves", "valves")
    add_nodes_from_category("Junctions", "junctions")
    add_nodes_from_category("Safety Devices", "safety_devices")
    
    # Add user-added canvas components
    if canvas_data and "user_components" in canvas_data:
        for comp_id, comp in canvas_data["user_components"].items():
            tag = comp.get("label", f"User_{comp_id}")
            comp_type = comp.get("type", "equipment")
            
            # Get position from canvas
            pos_x = comp.get("x", 400 + len(net.get_nodes()) * 50)
            pos_y = comp.get("y", 300 + (len(net.get_nodes()) % 3) * 100)
            
            # Scale canvas coordinates to network coordinates (1200x700 -> 800x600)
            network_x = (pos_x / 1200) * 800
            network_y = (pos_y / 700) * 600
            
            node_positions[tag] = (network_x, network_y)
            
            # Get properties for component type
            props = category_properties.get(comp_type.title(), {"color": "#95a5a6", "shape": "dot", "size": 15})
            
            # Create detailed title
            title = f"<b>Tag:</b> {tag}<br><b>Category:</b> User {comp_type.title()}<br><b>Source:</b> User Added"
            
            # Add node with position
            net.add_node(tag, 
                       label=comp.get("label", tag), 
                       title=title, 
                       x=network_x,
                       y=network_y,
                       **props)
    
    # Skip creating line nodes - we'll connect equipment directly

    # Add edges based on connections with orthogonal routing
    all_nodes = net.get_nodes()
    
    def create_orthogonal_edge(source_id, dest_id, title, color="#666666", width=2):
        """Create an edge with orthogonal routing (horizontal/vertical lines)"""
        if source_id not in node_positions or dest_id not in node_positions:
            return
            
        source_pos = node_positions[source_id]
        dest_pos = node_positions[dest_id]
        
        # Calculate orthogonal waypoints for L-shape routing
        # Strategy: Go horizontal first, then vertical
        waypoint1_x = dest_pos[0]  # Same X as destination
        waypoint1_y = source_pos[1]  # Same Y as source
        
        # Create intermediate waypoint node (invisible)
        waypoint_id = f"waypoint_{source_id}_{dest_id}"
        
        # Add invisible waypoint node (visible but no label)
        net.add_node(waypoint_id, 
                    x=waypoint1_x, 
                    y=waypoint1_y,
                    size=0,  # Invisible node
                    color="transparent",
                    borderWidth=0,
                    label="",  # No label
                    font={"size": 0},  # No font size
                    hidden=False)  # Keep node for connections
        
        # Add edges: source -> waypoint -> destination (no labels, with arrows)
        net.add_edge(source_id, waypoint_id, 
                    color=color,
                    width=width,
                    label="",
                    font={"size": 0},
                    arrows="to")
        net.add_edge(waypoint_id, dest_id,
                    color=color,
                    width=width,
                    label="",
                    font={"size": 0},
                    arrows="to")
    
    # Connect equipment directly through lines
    if "lines" in data and data["lines"]:
        for line in data["lines"]:
            source = line.get('source_tag')
            dest = line.get('destination_tag')
            line_type = line.get('line_type', 'process')
            
            # Direct connection between equipment with orthogonal routing
            if source and dest and source in all_nodes and dest in all_nodes:
                # Choose color based on line type
                if line_type in ['instrument_signal', 'electrical_signal', 'pneumatic']:
                    edge_color = "#e74c3c"  # Red for signal lines
                    edge_width = 4
                else:
                    edge_color = "#333333"  # Dark gray for process lines
                    edge_width = 5
                
                create_orthogonal_edge(source, dest, "", edge_color, edge_width)
    
    # Enhanced connection generation - create connections based on proximity and logical relationships
    def create_proximity_connections():
        """Create connections between nearby components that might be connected."""
        all_node_positions = {}
        
        # Get positions of all nodes
        for node_id in all_nodes:
            if node_id in node_positions:
                all_node_positions[node_id] = node_positions[node_id]
        
        # Create connections between nearby equipment
        equipment_nodes = [node_id for node_id in all_nodes if node_id in node_positions]
        
        for i, source in enumerate(equipment_nodes):
            for dest in equipment_nodes[i+1:]:
                if source in all_node_positions and dest in all_node_positions:
                    source_pos = all_node_positions[source]
                    dest_pos = all_node_positions[dest]
                    
                    # Calculate distance
                    distance = ((source_pos[0] - dest_pos[0])**2 + (source_pos[1] - dest_pos[1])**2)**0.5
                    
                    # Connect if within reasonable distance (adjust threshold as needed)
                    if distance < 200:  # Adjust this threshold based on your needs
                        # Check if connection already exists
                        existing_edges = net.get_edges()
                        connection_exists = any(
                            (edge['from'] == source and edge['to'] == dest) or 
                            (edge['from'] == dest and edge['to'] == source)
                            for edge in existing_edges
                        )
                        
                        if not connection_exists:
                            create_orthogonal_edge(source, dest, "", "#95a5a6", 3)  # Light gray for proximity connections
    
    # Create proximity-based connections
    create_proximity_connections()
    
    # Add control relationships with orthogonal routing
    if "control_relationships" in data and data["control_relationships"]:
        for rel in data["control_relationships"]:
            source = rel.get('source_tag')
            dest = rel.get('destination_tag')
            rel_type = rel.get('relationship_type', 'controls')
            
            if source and dest and source in all_nodes and dest in all_nodes:
                edge_color = "#e74c3c" if rel_type == "controls" else "#f39c12"
                create_orthogonal_edge(source, dest,
                                     "",  # No label for cleaner appearance
                                     edge_color, 4)

    # Generate HTML with enhanced styling
    output_dir = "temp_uploads"
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "pid_knowledge_graph.html")
    
    html_content = net.generate_html()
    
    # Add custom CSS for better styling and hide waypoint labels
    enhanced_html = html_content.replace(
        '</head>',
        '''
        <style>
        .vis-network {
            border: 2px solid #ddd;
            border-radius: 8px;
        }
        .vis-tooltip {
            background-color: rgba(0,0,0,0.8) !important;
            color: white !important;
            border-radius: 4px !important;
            padding: 8px !important;
        }
        /* Hide waypoint labels but keep connections */
        .vis-network .vis-label[data-id*="waypoint"] {
            display: none !important;
        }
        .vis-network .vis-label[data-id*="user_waypoint"] {
            display: none !important;
        }
        /* Ensure waypoint nodes are invisible but connections remain */
        .vis-network .vis-node[data-id*="waypoint"] {
            opacity: 0 !important;
        }
        .vis-network .vis-node[data-id*="user_waypoint"] {
            opacity: 0 !important;
        }
        </style>
        <script>
        // Additional JavaScript to hide waypoint labels but keep connections
        document.addEventListener('DOMContentLoaded', function() {
            setTimeout(function() {
                const network = document.querySelector('.vis-network');
                if (network) {
                    // Hide waypoint labels
                    const labels = network.querySelectorAll('.vis-label');
                    labels.forEach(function(label) {
                        const id = label.getAttribute('data-id');
                        if (id && (id.includes('waypoint') || id.includes('user_waypoint'))) {
                            label.style.display = 'none';
                        }
                    });
                    
                    // Make waypoint nodes invisible but keep them for connections
                    const nodes = network.querySelectorAll('.vis-node');
                    nodes.forEach(function(node) {
                        const id = node.getAttribute('data-id');
                        if (id && (id.includes('waypoint') || id.includes('user_waypoint'))) {
                            node.style.opacity = '0';
                            node.style.pointerEvents = 'none';
                        }
                    });
                }
            }, 1000);
        });
        </script>
        </head>
        '''
    )
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(enhanced_html)
        
    return output_path


def export_graph_as_pdf(data, output_path="pid_graph_export.pdf", drawing_name="None", drawing_number="None", system_number="None", revision="None", canvas_data=None):
    """
    Exports the P&ID graph as a PDF file with proper positioning based on bounding boxes.
    Includes both AI-detected components and user-added canvas components.
    """
    # Create a NetworkX graph for PDF export
    G = nx.DiGraph()
    
    # Category colors and shapes for PDF
    category_styles = {
        "Equipment": {"color": "#3498db", "shape": "s", "size": 300},
        "Instrumentation": {"color": "#f1c40f", "shape": "o", "size": 200},
        "Valves": {"color": "#2ecc71", "shape": "^", "size": 150},
        "Lines": {"color": "#e74c3c", "shape": "D", "size": 80},
        "Junctions": {"color": "#9b59b6", "shape": "d", "size": 120},
        "Safety Devices": {"color": "#e67e22", "shape": "*", "size": 200},
    }
    
    node_positions = {}
    node_attributes = {}
    
    def add_nodes_from_category(category_name, category_key):
        if category_key in data and data[category_key]:
            style = category_styles.get(category_name, {"color": "#95a5a6", "shape": "o", "size": 100})
            for item in data[category_key]:
                tag = item.get('tag') or item.get('label') or item.get('junction_id')
                if not tag:
                    continue
                    
                # Get bounding box coordinates
                bbox = item.get('bounding_box')
                if bbox and len(bbox) == 4:
                    x1, y1, x2, y2 = bbox
                    center_x = (x1 + x2) / 2
                    center_y = (y1 + y2) / 2
                    
                    # Scale coordinates for PDF (0-1000 -> 0-10)
                    pos_x = (center_x / 1000) * 10
                    pos_y = (center_y / 1000) * 8
                    
                    node_positions[tag] = (pos_x, pos_y)
                else:
                    # Fallback positioning
                    pos_x = 5 + len(G.nodes()) * 0.5
                    pos_y = 4 + (len(G.nodes()) % 3) * 1
                    node_positions[tag] = (pos_x, pos_y)
                
                # Store node attributes
                node_attributes[tag] = {
                    'category': category_name,
                    'style': style,
                    'details': {k: v for k, v in item.items() if k not in ['tag', 'bounding_box', 'label', 'junction_id']},
                    'display_label': item.get('description') or item.get('type') or tag
                }
                
                G.add_node(tag)
    
    # Add nodes from all categories
    add_nodes_from_category("Equipment", "equipment")
    add_nodes_from_category("Instrumentation", "instrumentation")
    add_nodes_from_category("Valves", "valves")
    add_nodes_from_category("Junctions", "junctions")
    add_nodes_from_category("Safety Devices", "safety_devices")
    
    # Add user-added canvas components
    if canvas_data and "user_components" in canvas_data:
        for comp_id, comp in canvas_data["user_components"].items():
            tag = comp.get("label", f"User_{comp_id}")
            comp_type = comp.get("type", "equipment")
            
            # Get position from canvas
            pos_x = comp.get("x", 5 + len(G.nodes()) * 0.5)
            pos_y = comp.get("y", 4 + (len(G.nodes()) % 3) * 1)
            
            # Scale canvas coordinates to PDF coordinates (1200x700 -> 10x8)
            pdf_x = (pos_x / 1200) * 10
            pdf_y = (pos_y / 700) * 8
            
            node_positions[tag] = (pdf_x, pdf_y)
            
            # Get style for component type
            style = category_styles.get(comp_type.title(), category_styles["Equipment"])
            
            # Store node attributes
            node_attributes[tag] = {
                'category': f"User {comp_type.title()}",
                'style': style,
                'details': {"source": "user_added", "canvas_id": comp_id},
                'display_label': comp.get("label", tag)
            }
            
            G.add_node(tag)
    
    # Skip creating line nodes for PDF - connect equipment directly
    
    def create_orthogonal_edge_pdf(source_id, dest_id, label):
        """Create orthogonal edge for PDF with waypoints"""
        if source_id not in node_positions or dest_id not in node_positions:
            return
            
        source_pos = node_positions[source_id]
        dest_pos = node_positions[dest_id]
        
        # Calculate orthogonal waypoints for L-shape routing
        waypoint1_x = dest_pos[0]  # Same X as destination
        waypoint1_y = source_pos[1]  # Same Y as source
        
        # Add waypoint node
        waypoint_id = f"waypoint_{source_id}_{dest_id}"
        node_positions[waypoint_id] = (waypoint1_x, waypoint1_y)
        G.add_node(waypoint_id)
        
        # Add edges (no labels for cleaner appearance)
        G.add_edge(source_id, waypoint_id)
        G.add_edge(waypoint_id, dest_id)
        
        # Debug: print waypoint creation
        print(f"Created waypoint {waypoint_id} at ({waypoint1_x}, {waypoint1_y})")
        print(f"Edges: {source_id} -> {waypoint_id} -> {dest_id}")
    
    # Add edges with orthogonal routing - connect equipment directly
    if "lines" in data and data["lines"]:
        print(f"Processing {len(data['lines'])} lines for PDF")
        for line in data["lines"]:
            source = line.get('source_tag')
            dest = line.get('destination_tag')
            line_type = line.get('line_type', 'process')
            
            print(f"Line: {source} -> {dest} (type: {line_type})")
            
            # Direct connection between equipment with orthogonal routing
            if source and dest and source in G.nodes() and dest in G.nodes():
                print(f"Creating connection: {source} -> {dest}")
                create_orthogonal_edge_pdf(source, dest, "")
            else:
                print(f"Skipping line: {source} or {dest} not found in nodes")
                print(f"Available nodes: {list(G.nodes())}")
    
    # Add control relationships with orthogonal routing
    if "control_relationships" in data and data["control_relationships"]:
        for rel in data["control_relationships"]:
            source = rel.get('source_tag')
            dest = rel.get('destination_tag')
            rel_type = rel.get('relationship_type', 'controls')
            if source and dest and source in G.nodes() and dest in G.nodes():
                create_orthogonal_edge_pdf(source, dest, "")
    
    # Add user-created connections from canvas
    if canvas_data and "user_connections" in canvas_data:
        for conn in canvas_data["user_connections"]:
            # For user connections, we'll create direct lines between components
            # This is a simplified approach - in a full implementation, you'd want to
            # connect specific components based on user interaction
            if "x1" in conn and "y1" in conn and "x2" in conn and "y2" in conn:
                # Scale canvas coordinates to PDF coordinates
                pdf_x1 = (conn["x1"] / 1200) * 10
                pdf_y1 = (conn["y1"] / 700) * 8
                pdf_x2 = (conn["x2"] / 1200) * 10
                pdf_y2 = (conn["y2"] / 700) * 8
                
                # Create waypoint for orthogonal routing
                waypoint_id = f"user_waypoint_{len(G.nodes())}"
                waypoint_x = pdf_x2
                waypoint_y = pdf_y1
                
                node_positions[waypoint_id] = (waypoint_x, waypoint_y)
                G.add_node(waypoint_id)
                
                # Add edges for orthogonal connection
                G.add_edge(f"user_conn_start_{len(G.edges())}", waypoint_id)
                G.add_edge(waypoint_id, f"user_conn_end_{len(G.edges())}")
    
    if not G.nodes():
        return None
    
    # Create PDF
    with PdfPages(output_path) as pdf:
        fig, ax = plt.subplots(figsize=(12, 10))
        
        # Draw nodes
        for node in G.nodes():
            if node in node_positions:
                pos = node_positions[node]
                
                # Skip waypoint nodes (they're invisible but positions are needed for edges)
                if node.startswith('waypoint_') or node.startswith('user_waypoint_'):
                    continue
                    
                attrs = node_attributes.get(node, {})
                style = attrs.get('style', category_styles["Equipment"])
                
                ax.scatter(pos[0], pos[1], 
                          c=style['color'], 
                          s=style['size'], 
                          marker=style['shape'],
                          edgecolors='black',
                          linewidth=1,
                          alpha=0.8)
                
                # Add node label using display_label
                display_label = attrs.get('display_label', node)
                ax.annotate(display_label, (pos[0], pos[1]), 
                           xytext=(5, 5), textcoords='offset points',
                           fontsize=8, ha='left', va='bottom')
        
        # Draw edges
        print(f"Drawing {len(G.edges())} edges")
        for edge in G.edges():
            print(f"Drawing edge: {edge[0]} -> {edge[1]}")
            if edge[0] in node_positions and edge[1] in node_positions:
                pos1 = node_positions[edge[0]]
                pos2 = node_positions[edge[1]]
                print(f"  Positions: {pos1} -> {pos2}")
                
                # Different edge styles for different types
                edge_data = G.get_edge_data(edge[0], edge[1])
                edge_label = edge_data.get('label', '') if edge_data else ''
                
                # Determine line style and color
                if 'control' in str(edge_label).lower():
                    line_color = 'red'
                    line_style = '--'
                    line_width = 2
                elif 'user_waypoint' in edge[0] or 'user_waypoint' in edge[1]:
                    line_color = '#333333'
                    line_style = '-'
                    line_width = 2
                else:
                    line_color = '#333333'
                    line_style = '-'
                    line_width = 2
                
                # Draw all line segments (including waypoint connections)
                ax.plot([pos1[0], pos2[0]], [pos1[1], pos2[1]], 
                       color=line_color, linestyle=line_style, linewidth=line_width, alpha=0.8)
                
                # Add edge label (only for non-waypoint edges)
                if not (edge[0].startswith('waypoint_') or edge[1].startswith('waypoint_') or 
                        edge[0].startswith('user_waypoint_') or edge[1].startswith('user_waypoint_')):
                    mid_x = (pos1[0] + pos2[0]) / 2
                    mid_y = (pos1[1] + pos2[1]) / 2
                    if edge_label:
                        ax.annotate(edge_label, (mid_x, mid_y),
                                   fontsize=6, ha='center', va='center',
                                   bbox=dict(boxstyle="round,pad=0.2", facecolor='white', alpha=0.8))
        
        # Set up the plot
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 8)
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)
        ax.set_title(drawing_name, fontsize=16, fontweight='bold')
        
        # Add legend
        legend_elements = []
        for category, style in category_styles.items():
            legend_elements.append(plt.scatter([], [], c=style['color'], s=style['size'], 
                                             marker=style['shape'], label=category))
        
        ax.legend(handles=legend_elements, loc='upper right', bbox_to_anchor=(1, 1))
        
        # Add metadata
        metadata_text = f"Drawing Number: {drawing_number}\n"
        metadata_text += f"System Number: {system_number}\n"
        metadata_text += f"Revision: {revision}"
        ax.text(0.02, 0.98, metadata_text, transform=ax.transAxes, 
               fontsize=8, verticalalignment='top',
               bbox=dict(boxstyle="round,pad=0.3", facecolor='lightgray', alpha=0.8))
        
        plt.tight_layout()
        pdf.savefig(fig, dpi=300, bbox_inches='tight')
        plt.close()
        
    return output_path

