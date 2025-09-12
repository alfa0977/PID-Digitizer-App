# Interactive P&ID Canvas

## Overview

The Interactive P&ID Canvas is a powerful new feature that allows users to enhance AI-detected P&ID components with custom additions, creating complete process flow diagrams that combine automated detection with manual design capabilities.

## Features

### 🎨 Component Palette
- **Equipment**: Pumps, vessels, tanks, reactors
- **Instrumentation**: Pressure indicators, temperature sensors, flow meters
- **Valves**: Control valves, check valves, safety valves
- **Junctions**: Pipe junctions, tees, crosses
- **Safety Devices**: Relief valves, rupture discs, safety systems
- **Lines**: Process lines, instrument lines, electrical connections

### 🛠️ Drawing Tools
- **Select/Move Tool**: Select and reposition components
- **Line Drawing Tool**: Draw connections between components
- **Delete Tool**: Remove unwanted components or connections
- **Zoom Controls**: Zoom in/out and reset view

### 📊 Canvas Modes
- **Design Mode**: Interactive editing with drag-and-drop functionality
- **View Mode**: Clean view of the final integrated design

### 💾 Persistence
- **Save Design**: Save your canvas layout for later use
- **Load Design**: Restore previously saved designs
- **Session State**: Maintains canvas state during the session

## How to Use

### 1. Upload and Analyze P&ID
1. Upload your P&ID image file
2. Click "Analyze P&ID" to extract components using AI
3. Review the AI detections in the "Visual AI Detections" section

### 2. Access Interactive Canvas
1. Navigate to the "Interactive Knowledge Graph" tab
2. The canvas will automatically load with AI-detected components
3. Use the component palette on the left to add new components

### 3. Add Components
1. Select a component type from the palette (Equipment, Instrumentation, etc.)
2. Click "Add [Component Type]" to place it on the canvas
3. Components will appear at the center of the canvas
4. Use the Select tool to drag and position components

### 4. Draw Connections
1. Select the "Draw Line" tool from the toolbar
2. Click and drag to draw lines between components
3. Lines will automatically snap to create clean connections

### 5. Edit and Refine
1. Use the Select tool to move components around
2. Use the Delete tool to remove unwanted elements
3. Use zoom controls to work with precision
4. Switch between Design and View modes to see your progress

### 6. Export Complete Design
1. Fill in PDF metadata (Drawing Name, Number, System, Revision)
2. Click "Generate PDF with Canvas Design"
3. Download the complete P&ID that includes both AI-detected and user-added components

## Technical Implementation

### Architecture
- **Frontend**: HTML5 Canvas with Fabric.js for interactive graphics
- **Backend**: Python with Streamlit for UI and state management
- **Integration**: Seamless integration with existing AI analysis pipeline

### Component System
```python
component_types = {
    "equipment": {
        "label": "Equipment",
        "icon": "🏭",
        "color": "#3498db",
        "shape": "box",
        "size": 25
    },
    # ... other component types
}
```

### State Management
- Session state maintains canvas components and connections
- Automatic persistence during the session
- Save/load functionality for designs

### PDF Export Integration
- Combines AI-detected components with user additions
- Maintains proper positioning and scaling
- Includes all metadata and annotations

## File Structure

```
├── interactive_canvas.py      # Main canvas implementation
├── intelligence_builder.py     # Updated with canvas integration
├── app.py                     # Updated main application
├── test_canvas.py            # Test script
└── INTERACTIVE_CANVAS_README.md  # This documentation
```

## API Reference

### InteractiveCanvas Class

#### Methods
- `initialize_session_state()`: Initialize canvas state variables
- `render_component_palette()`: Render the component selection sidebar
- `render_canvas(data)`: Render the main interactive canvas
- `get_canvas_data()`: Get current canvas data for export
- `clear_canvas()`: Clear all user-added components

#### Properties
- `component_types`: Dictionary of available component types and their properties

### Integration Points

#### PDF Export
```python
pdf_path = export_graph_as_pdf(
    ai_data,
    output_path,
    drawing_name=drawing_name,
    drawing_number=drawing_number,
    system_number=system_number,
    revision=revision,
    canvas_data=canvas_data  # New parameter for user components
)
```

#### Canvas Data Structure
```python
canvas_data = {
    "user_components": {
        "component_id": {
            "id": "unique_id",
            "type": "equipment",
            "label": "Component Name",
            "x": 400,
            "y": 300,
            "properties": {...}
        }
    },
    "user_connections": [
        {
            "id": "connection_id",
            "x1": 100, "y1": 100,
            "x2": 200, "y2": 200
        }
    ],
    "canvas_mode": "design"
}
```

## Best Practices

### Design Workflow
1. **Start with AI Analysis**: Let the AI detect existing components first
2. **Review Detections**: Check the AI results for accuracy
3. **Add Missing Components**: Use the canvas to add components not detected
4. **Connect Components**: Draw lines to show process flow
5. **Refine Layout**: Position components for optimal readability
6. **Export Final Design**: Generate PDF with complete design

### Component Placement
- Place components logically following process flow
- Maintain adequate spacing between components
- Use consistent positioning for similar component types
- Consider reading flow (typically left-to-right, top-to-bottom)

### Line Drawing
- Draw lines to show actual process connections
- Use orthogonal (L-shaped) routing for clean appearance
- Avoid crossing lines when possible
- Label important connections when needed

## Troubleshooting

### Common Issues

#### Canvas Not Loading
- Check browser compatibility (requires modern browser with Canvas support)
- Ensure JavaScript is enabled
- Try refreshing the page

#### Components Not Appearing
- Check that AI analysis completed successfully
- Verify component palette buttons are working
- Try clearing canvas and re-adding components

#### PDF Export Issues
- Ensure all required metadata fields are filled
- Check that canvas has components to export
- Verify file permissions for PDF generation

#### Performance Issues
- Limit the number of components on canvas (recommended: <100)
- Use zoom controls to work with large designs
- Clear canvas periodically to free memory

## Future Enhancements

### Planned Features
- **Component Templates**: Pre-defined component configurations
- **Auto-Connection**: Automatic line drawing between compatible components
- **Layer Management**: Separate layers for different system types
- **Collaborative Editing**: Multiple users working on the same design
- **Version Control**: Track changes and maintain design history
- **Advanced Export**: Additional export formats (SVG, DXF, etc.)

### Integration Opportunities
- **CAD Integration**: Import/export with CAD systems
- **Database Integration**: Store designs in project databases
- **API Integration**: Connect with external engineering tools
- **Mobile Support**: Touch-friendly interface for tablets

## Support

For issues or questions about the Interactive Canvas:
1. Check this documentation first
2. Review the test script (`test_canvas.py`) for examples
3. Check the main application logs for error messages
4. Ensure all dependencies are properly installed

## Dependencies

- Streamlit >= 1.28.0
- Fabric.js (loaded via CDN)
- Python 3.8+
- Modern web browser with Canvas support
