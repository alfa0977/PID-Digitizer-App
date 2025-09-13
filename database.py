import sqlite3
import os
import json
import pandas as pd
from datetime import datetime

DB_FILE = os.path.join("data", "pid_database.db")

def setup_database():
    """Creates the database and all necessary tables if they don't exist."""
    os.makedirs(os.path.dirname(DB_FILE), exist_ok=True)
    
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Equipment table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS equipment (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_image TEXT NOT NULL,
            tag TEXT,
            type TEXT,
            iso_class TEXT,
            iso_subclass TEXT,
            description TEXT,
            connections TEXT,
            bounding_box TEXT,
            status TEXT DEFAULT 'pending_review',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Instrumentation table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS instrumentation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_image TEXT NOT NULL,
            tag TEXT,
            type TEXT,
            description TEXT,
            connections TEXT,
            bounding_box TEXT,
            status TEXT DEFAULT 'pending_review',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Lines table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_image TEXT NOT NULL,
            line_number TEXT,
            type TEXT,
            description TEXT,
            connections TEXT,
            bounding_box TEXT,
            status TEXT DEFAULT 'pending_review',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Valves table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS valves (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_image TEXT NOT NULL,
            tag TEXT,
            type TEXT,
            description TEXT,
            connections TEXT,
            bounding_box TEXT,
            status TEXT DEFAULT 'pending_review',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Junctions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS junctions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_image TEXT NOT NULL,
            tag TEXT,
            type TEXT,
            description TEXT,
            connections TEXT,
            bounding_box TEXT,
            status TEXT DEFAULT 'pending_review',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Control relationships table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS control_relationships (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_image TEXT NOT NULL,
            controller TEXT,
            controlled_element TEXT,
            relationship_type TEXT,
            description TEXT,
            status TEXT DEFAULT 'pending_review',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Annotations table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS annotations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_image TEXT NOT NULL,
            text TEXT,
            type TEXT,
            bounding_box TEXT,
            status TEXT DEFAULT 'pending_review',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Safety devices table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS safety_devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_image TEXT NOT NULL,
            tag TEXT,
            type TEXT,
            description TEXT,
            connections TEXT,
            bounding_box TEXT,
            status TEXT DEFAULT 'pending_review',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Analysis sessions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analysis_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_image TEXT NOT NULL,
            analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            total_components INTEGER,
            status TEXT DEFAULT 'completed',
            notes TEXT
        )
    """)
    
    conn.commit()
    conn.close()
    print("Database setup complete with all tables.")

def save_to_db(data, image_name):
    """Saves the extracted data to the database across all component types."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    total_saved = 0
    
    # Save equipment
    equipment_list = data.get("equipment", [])
    for item in equipment_list:
        cursor.execute("""
            INSERT INTO equipment (source_image, tag, type, iso_class, iso_subclass, description, connections, bounding_box)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            image_name, 
            item.get('tag'), 
            item.get('type'), 
            item.get('iso_class'), 
            item.get('iso_subclass'),
            item.get('description'), 
            json.dumps(item.get('connections', [])),
            json.dumps(item.get('bounding_box', []))
        ))
        total_saved += 1
    
    # Save instrumentation
    instrumentation_list = data.get("instrumentation", [])
    for item in instrumentation_list:
        cursor.execute("""
            INSERT INTO instrumentation (source_image, tag, type, description, connections, bounding_box)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            image_name,
            item.get('tag'),
            item.get('type'),
            item.get('description'),
            json.dumps(item.get('connections', [])),
            json.dumps(item.get('bounding_box', []))
        ))
        total_saved += 1
    
    # Save lines
    lines_list = data.get("lines", [])
    for item in lines_list:
        cursor.execute("""
            INSERT INTO lines (source_image, line_number, type, description, connections, bounding_box)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            image_name,
            item.get('line_number'),
            item.get('type'),
            item.get('description'),
            json.dumps(item.get('connections', [])),
            json.dumps(item.get('bounding_box', []))
        ))
        total_saved += 1
    
    # Save valves
    valves_list = data.get("valves", [])
    for item in valves_list:
        cursor.execute("""
            INSERT INTO valves (source_image, tag, type, description, connections, bounding_box)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            image_name,
            item.get('tag'),
            item.get('type'),
            item.get('description'),
            json.dumps(item.get('connections', [])),
            json.dumps(item.get('bounding_box', []))
        ))
        total_saved += 1
    
    # Save junctions
    junctions_list = data.get("junctions", [])
    for item in junctions_list:
        cursor.execute("""
            INSERT INTO junctions (source_image, tag, type, description, connections, bounding_box)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            image_name,
            item.get('tag'),
            item.get('type'),
            item.get('description'),
            json.dumps(item.get('connections', [])),
            json.dumps(item.get('bounding_box', []))
        ))
        total_saved += 1
    
    # Save control relationships
    control_list = data.get("control_relationships", [])
    for item in control_list:
        cursor.execute("""
            INSERT INTO control_relationships (source_image, controller, controlled_element, relationship_type, description)
            VALUES (?, ?, ?, ?, ?)
        """, (
            image_name,
            item.get('controller'),
            item.get('controlled_element'),
            item.get('relationship_type'),
            item.get('description')
        ))
        total_saved += 1
    
    # Save annotations
    annotations_list = data.get("annotations", [])
    for item in annotations_list:
        cursor.execute("""
            INSERT INTO annotations (source_image, text, type, bounding_box)
            VALUES (?, ?, ?, ?)
        """, (
            image_name,
            item.get('text'),
            item.get('type'),
            json.dumps(item.get('bounding_box', []))
        ))
        total_saved += 1
    
    # Save safety devices
    safety_list = data.get("safety_devices", [])
    for item in safety_list:
        cursor.execute("""
            INSERT INTO safety_devices (source_image, tag, type, description, connections, bounding_box)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            image_name,
            item.get('tag'),
            item.get('type'),
            item.get('description'),
            json.dumps(item.get('connections', [])),
            json.dumps(item.get('bounding_box', []))
        ))
        total_saved += 1
    
    # Save analysis session record
    cursor.execute("""
        INSERT INTO analysis_sessions (source_image, total_components, status)
        VALUES (?, ?, ?)
    """, (
        image_name,
        total_saved,
        'completed'
    ))
    
    conn.commit()
    conn.close()
    print(f"Saved {total_saved} components to the database.")

def get_analysis_history():
    """Retrieves analysis history from the database."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT source_image, analysis_date, total_components, status, notes
        FROM analysis_sessions
        ORDER BY analysis_date DESC
    """)
    
    results = cursor.fetchall()
    conn.close()
    
    return results

def get_components_by_image(image_name):
    """Retrieves all components for a specific image."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    components = {}
    
    # Get equipment
    cursor.execute("SELECT * FROM equipment WHERE source_image = ?", (image_name,))
    components['equipment'] = cursor.fetchall()
    
    # Get instrumentation
    cursor.execute("SELECT * FROM instrumentation WHERE source_image = ?", (image_name,))
    components['instrumentation'] = cursor.fetchall()
    
    # Get lines
    cursor.execute("SELECT * FROM lines WHERE source_image = ?", (image_name,))
    components['lines'] = cursor.fetchall()
    
    # Get valves
    cursor.execute("SELECT * FROM valves WHERE source_image = ?", (image_name,))
    components['valves'] = cursor.fetchall()
    
    # Get junctions
    cursor.execute("SELECT * FROM junctions WHERE source_image = ?", (image_name,))
    components['junctions'] = cursor.fetchall()
    
    # Get control relationships
    cursor.execute("SELECT * FROM control_relationships WHERE source_image = ?", (image_name,))
    components['control_relationships'] = cursor.fetchall()
    
    # Get annotations
    cursor.execute("SELECT * FROM annotations WHERE source_image = ?", (image_name,))
    components['annotations'] = cursor.fetchall()
    
    # Get safety devices
    cursor.execute("SELECT * FROM safety_devices WHERE source_image = ?", (image_name,))
    components['safety_devices'] = cursor.fetchall()
    
    conn.close()
    return components

def update_component_status(table_name, component_id, status):
    """Updates the status of a component."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute(f"UPDATE {table_name} SET status = ? WHERE id = ?", (status, component_id))
    conn.commit()
    conn.close()
    
    print(f"Updated {table_name} component {component_id} status to {status}")

def get_all_pending_items():
    """Get all items pending review from all tables."""
    conn = sqlite3.connect(DB_FILE)
    
    # Get all table names
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    tables = [row[0] for row in cursor.fetchall()]
    
    all_items = []
    
    for table in tables:
        if table == 'analysis_sessions':
            continue
            
        try:
            query = f"SELECT *, '{table}' as table_name FROM {table} WHERE status = 'pending_review'"
            df = pd.read_sql_query(query, conn)
            if not df.empty:
                all_items.append(df)
        except Exception as e:
            print(f"Error reading table {table}: {e}")
    
    conn.close()
    
    if all_items:
        return pd.concat(all_items, ignore_index=True)
    else:
        return pd.DataFrame()

def update_item_data(table_name, item_id, field_updates):
    """Update specific fields of an item."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Build dynamic update query
    set_clause = ", ".join([f"{field} = ?" for field in field_updates.keys()])
    values = list(field_updates.values()) + [item_id]
    
    query = f"UPDATE {table_name} SET {set_clause} WHERE id = ?"
    cursor.execute(query, values)
    conn.commit()
    conn.close()
    
    return True

def get_review_statistics():
    """Get statistics about review status across all tables."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Get all table names
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    tables = [row[0] for row in cursor.fetchall()]
    
    statistics = {}
    
    for table in tables:
        if table == 'analysis_sessions':
            continue
            
        try:
            cursor.execute(f"""
                SELECT status, COUNT(*) as count 
                FROM {table} 
                GROUP BY status
            """)
            results = cursor.fetchall()
            
            table_stats = {}
            for status, count in results:
                table_stats[status] = count
            
            statistics[table] = table_stats
        except Exception as e:
            print(f"Error getting statistics for table {table}: {e}")
    
    conn.close()
    return statistics

def bulk_update_status(table_names, status):
    """Bulk update status for multiple tables."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    updated_count = 0
    
    for table_name in table_names:
        try:
            cursor.execute(f"UPDATE {table_name} SET status = ? WHERE status = 'pending_review'", (status,))
            updated_count += cursor.rowcount
        except Exception as e:
            print(f"Error updating table {table_name}: {e}")
    
    conn.commit()
    conn.close()
    
    return updated_count