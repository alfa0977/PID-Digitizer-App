from pyvis.network import Network
import os
import json
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.backends.backend_pdf import PdfPages
import networkx as nx

def build_knowledge_graph_from_tables(data):
    """
    Builds an interactive knowledge graph from the category-based AI data,
    using bounding box coordinates for proper positioning.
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
    
    # Add line nodes (for line number tags)
    if "lines" in data and data["lines"]:
        for line in data["lines"]:
            line_tag = line.get('line_number_tag')
            if line_tag and line_tag not in net.get_nodes():
                bbox = line.get('bounding_box')
                if bbox and len(bbox) == 4:
                    x1, y1, x2, y2 = bbox
                    center_x = (x1 + x2) / 2
                    center_y = (y1 + y2) / 2
                    pos_x = (center_x / 1000) * 800
                    pos_y = (center_y / 1000) * 600
                    node_positions[line_tag] = (pos_x, pos_y)
                else:
                    pos_x = 400 + len(net.get_nodes()) * 30
                    pos_y = 200 + (len(net.get_nodes()) % 4) * 80
                    node_positions[line_tag] = (pos_x, pos_y)
                
                title = f"<b>Line:</b> {line_tag}<br><b>Type:</b> {line.get('line_type', 'Unknown')}<br>"
                title += f"<b>Source:</b> {line.get('source_tag', 'Unknown')}<br>"
                title += f"<b>Destination:</b> {line.get('destination_tag', 'Unknown')}<br>"
                
                net.add_node(line_tag,
                           label=line_tag,
                           title=title,
                           x=node_positions[line_tag][0],
                           y=node_positions[line_tag][1],
                           **category_properties["Lines"])

    # Add edges based on connections with orthogonal routing
    all_nodes = net.get_nodes()
    
    def create_orthogonal_edge(source_id, dest_id, title, color="#666666", width=2):
        """Create an edge with orthogonal routing (horizontal/vertical lines)"""
        if source_id not in node_positions or dest_id not in node_positions:
            return
            
        source_pos = node_positions[source_id]
        dest_pos = node_positions[dest_id]
        
        # Calculate orthogonal waypoints
        # Strategy: Go horizontal first, then vertical (L-shape)
        mid_x = (source_pos[0] + dest_pos[0]) / 2
        mid_y = source_pos[1]  # Start at source Y level
        
        # Create intermediate waypoint node (invisible)
        waypoint_id = f"waypoint_{source_id}_{dest_id}"
        
        # Add invisible waypoint node
        net.add_node(waypoint_id, 
                    x=mid_x, 
                    y=mid_y,
                    size=0,  # Invisible
                    color="transparent",
                    borderWidth=0)
        
        # Add edges: source -> waypoint -> destination
        net.add_edge(source_id, waypoint_id, 
                    title=title,
                    color=color,
                    width=width)
        net.add_edge(waypoint_id, dest_id,
                    title=title,
                    color=color,
                    width=width)
    
    # Connect equipment through lines
    if "lines" in data and data["lines"]:
        for line in data["lines"]:
            source = line.get('source_tag')
            dest = line.get('destination_tag')
            line_tag = line.get('line_number_tag')
            line_type = line.get('line_type', 'process')
            
            # If we have a line tag, connect through the line node
            if line_tag and line_tag in all_nodes:
                # Connect source to line with orthogonal routing
                if source and source in all_nodes:
                    create_orthogonal_edge(source, line_tag, 
                                         f"Line: {line_tag} ({line_type})",
                                         "#666666", 2)
                
                # Connect line to destination with orthogonal routing
                if dest and dest in all_nodes:
                    create_orthogonal_edge(line_tag, dest,
                                         f"Line: {line_tag} ({line_type})",
                                         "#666666", 2)
            else:
                # Direct connection between equipment with orthogonal routing
                if source and dest and source in all_nodes and dest in all_nodes:
                    create_orthogonal_edge(source, dest,
                                         f"Process Line ({line_type})",
                                         "#666666", 2)
    
    # Add control relationships with orthogonal routing
    if "control_relationships" in data and data["control_relationships"]:
        for rel in data["control_relationships"]:
            source = rel.get('source_tag')
            dest = rel.get('destination_tag')
            rel_type = rel.get('relationship_type', 'controls')
            
            if source and dest and source in all_nodes and dest in all_nodes:
                edge_color = "#e74c3c" if rel_type == "controls" else "#f39c12"
                create_orthogonal_edge(source, dest,
                                     f"{rel_type.title()}: {source} → {dest}",
                                     edge_color, 3)

    # Generate HTML with enhanced styling
    output_dir = "temp_uploads"
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "pid_knowledge_graph.html")
    
    html_content = net.generate_html()
    
    # Add custom CSS for better styling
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
        </style>
        </head>
        '''
    )
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(enhanced_html)
        
    return output_path


def export_graph_as_pdf(data, output_path="pid_graph_export.pdf"):
    """
    Exports the P&ID graph as a PDF file with proper positioning based on bounding boxes.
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
    
    # Add line nodes
    if "lines" in data and data["lines"]:
        for line in data["lines"]:
            line_tag = line.get('line_number_tag')
            if line_tag and line_tag not in G.nodes():
                bbox = line.get('bounding_box')
                if bbox and len(bbox) == 4:
                    x1, y1, x2, y2 = bbox
                    center_x = (x1 + x2) / 2
                    center_y = (y1 + y2) / 2
                    pos_x = (center_x / 1000) * 10
                    pos_y = (center_y / 1000) * 8
                    node_positions[line_tag] = (pos_x, pos_y)
                else:
                    pos_x = 5 + len(G.nodes()) * 0.3
                    pos_y = 2 + (len(G.nodes()) % 4) * 0.8
                    node_positions[line_tag] = (pos_x, pos_y)
                
                node_attributes[line_tag] = {
                    'category': 'Lines',
                    'style': category_styles["Lines"],
                    'details': {k: v for k, v in line.items() if k not in ['line_number_tag', 'bounding_box']},
                    'display_label': line_tag
                }
                
                G.add_node(line_tag)
    
    def create_orthogonal_edge_pdf(source_id, dest_id, label):
        """Create orthogonal edge for PDF with waypoints"""
        if source_id not in node_positions or dest_id not in node_positions:
            return
            
        source_pos = node_positions[source_id]
        dest_pos = node_positions[dest_id]
        
        # Calculate orthogonal waypoints (L-shape)
        mid_x = (source_pos[0] + dest_pos[0]) / 2
        mid_y = source_pos[1]
        
        # Add waypoint node
        waypoint_id = f"waypoint_{source_id}_{dest_id}"
        node_positions[waypoint_id] = (mid_x, mid_y)
        G.add_node(waypoint_id)
        
        # Add edges
        G.add_edge(source_id, waypoint_id, label=label)
        G.add_edge(waypoint_id, dest_id, label=label)
    
    # Add edges with orthogonal routing
    if "lines" in data and data["lines"]:
        for line in data["lines"]:
            source = line.get('source_tag')
            dest = line.get('destination_tag')
            line_tag = line.get('line_number_tag')
            line_type = line.get('line_type', 'process')
            
            if line_tag and line_tag in G.nodes():
                # Connect through line node with orthogonal routing
                if source and source in G.nodes():
                    create_orthogonal_edge_pdf(source, line_tag, f"{line_tag} ({line_type})")
                if dest and dest in G.nodes():
                    create_orthogonal_edge_pdf(line_tag, dest, f"{line_tag} ({line_type})")
            else:
                # Direct connection with orthogonal routing
                if source and dest and source in G.nodes() and dest in G.nodes():
                    create_orthogonal_edge_pdf(source, dest, f"Process Line ({line_type})")
    
    # Add control relationships with orthogonal routing
    if "control_relationships" in data and data["control_relationships"]:
        for rel in data["control_relationships"]:
            source = rel.get('source_tag')
            dest = rel.get('destination_tag')
            rel_type = rel.get('relationship_type', 'controls')
            if source and dest and source in G.nodes() and dest in G.nodes():
                create_orthogonal_edge_pdf(source, dest, rel_type)
    
    if not G.nodes():
        return None
    
    # Create PDF
    with PdfPages(output_path) as pdf:
        fig, ax = plt.subplots(figsize=(12, 10))
        
        # Draw nodes
        for node in G.nodes():
            if node in node_positions:
                pos = node_positions[node]
                
                # Skip waypoint nodes (they're invisible)
                if node.startswith('waypoint_'):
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
        for edge in G.edges():
            if edge[0] in node_positions and edge[1] in node_positions:
                pos1 = node_positions[edge[0]]
                pos2 = node_positions[edge[1]]
                
                # Different edge styles for different types
                edge_data = G.get_edge_data(edge[0], edge[1])
                edge_label = edge_data.get('label', '') if edge_data else ''
                
                # Determine line style
                if 'control' in str(edge_label).lower():
                    line_style = 'r--'
                    line_width = 2
                else:
                    line_style = 'k-'
                    line_width = 1.5
                
                # Draw orthogonal line segments
                if edge[0].startswith('waypoint_') or edge[1].startswith('waypoint_'):
                    # This is part of an orthogonal connection
                    ax.plot([pos1[0], pos2[0]], [pos1[1], pos2[1]], 
                           line_style, linewidth=line_width, alpha=0.6)
                else:
                    # Regular edge
                    ax.plot([pos1[0], pos2[0]], [pos1[1], pos2[1]], 
                           line_style, linewidth=line_width, alpha=0.6)
                
                # Add edge label (only for non-waypoint edges)
                if not (edge[0].startswith('waypoint_') or edge[1].startswith('waypoint_')):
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
        ax.set_title('P&ID Process Flow Diagram', fontsize=16, fontweight='bold')
        
        # Add legend
        legend_elements = []
        for category, style in category_styles.items():
            legend_elements.append(plt.scatter([], [], c=style['color'], s=style['size'], 
                                             marker=style['shape'], label=category))
        
        ax.legend(handles=legend_elements, loc='upper right', bbox_to_anchor=(1, 1))
        
        # Add metadata
        metadata = data.get('metadata', {})
        if metadata:
            metadata_text = f"Drawing: {metadata.get('drawing_title', 'N/A')}\n"
            metadata_text += f"Number: {metadata.get('drawing_number', 'N/A')}\n"
            metadata_text += f"Revision: {metadata.get('revision', 'N/A')}"
            ax.text(0.02, 0.98, metadata_text, transform=ax.transAxes, 
                   fontsize=8, verticalalignment='top',
                   bbox=dict(boxstyle="round,pad=0.3", facecolor='lightgray', alpha=0.8))
        
        plt.tight_layout()
        pdf.savefig(fig, dpi=300, bbox_inches='tight')
        plt.close()
        
    return output_path

