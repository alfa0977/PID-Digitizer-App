import streamlit as st
import pandas as pd
import sqlite3
import os
import json
from datetime import datetime

DB_FILE = os.path.join("data", "pid_database.db")

st.set_page_config(page_title="Review Dashboard", layout="wide")
st.title("🔍 P&ID Review Dashboard")
st.write("Review and approve items extracted by the AI that are pending approval.")

# Initialize session state for editing
if 'editing_item' not in st.session_state:
    st.session_state.editing_item = None
if 'editing_table' not in st.session_state:
    st.session_state.editing_table = None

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
            st.error(f"Error reading table {table}: {e}")
    
    conn.close()
    
    if all_items:
        return pd.concat(all_items, ignore_index=True)
    else:
        return pd.DataFrame()

def update_item_status(table_name, item_id, status):
    """Update the status of an item."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute(f"UPDATE {table_name} SET status = ? WHERE id = ?", (status, item_id))
    conn.commit()
    conn.close()
    
    return True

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

def get_item_details(table_name, item_id):
    """Get detailed information about a specific item."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute(f"SELECT * FROM {table_name} WHERE id = ?", (item_id,))
    result = cursor.fetchone()
    
    # Get column names
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [row[1] for row in cursor.fetchall()]
    
    conn.close()
    
    if result:
        return dict(zip(columns, result))
    return None

if not os.path.exists(DB_FILE):
    st.warning("Database not found. Please analyze an image on the main page first.")
else:
    # Get all pending items
    df = get_all_pending_items()

    if df.empty:
        st.success("✅ No items are currently pending review!")
    else:
        st.info(f"📋 You have {len(df)} item(s) to review.")
        
        # Group by table type for better organization
        st.subheader("📊 Items by Category")
        
        for table_name in df['table_name'].unique():
            table_items = df[df['table_name'] == table_name]
            st.write(f"**{table_name.title()}**: {len(table_items)} items")
        
        st.write("---")
        
        # Display items for review
        for idx, row in df.iterrows():
            table_name = row['table_name']
            item_id = row['id']
            
            with st.expander(f"🔍 {table_name.title()} - ID: {item_id} - Tag: {row.get('tag', 'N/A')}", expanded=False):
                
                # Display current item data
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.write("**Current Data:**")
                    
                    # Create editable fields for text data
                    editable_fields = {}
                    
                    for field, value in row.items():
                        if field in ['id', 'source_image', 'table_name', 'status', 'created_at']:
                            continue
                        
                        if field in ['connections', 'bounding_box'] and value:
                            try:
                                # Handle JSON fields
                                if isinstance(value, str):
                                    json_data = json.loads(value)
                                    st.write(f"**{field.replace('_', ' ').title()}:**")
                                    st.json(json_data)
                                else:
                                    st.write(f"**{field.replace('_', ' ').title()}:** {value}")
                            except:
                                st.write(f"**{field.replace('_', ' ').title()}:** {value}")
                        else:
                            # Regular text fields - make them editable
                            if value is None:
                                value = ""
                            
                            new_value = st.text_input(
                                f"{field.replace('_', ' ').title()}:",
                                value=str(value),
                                key=f"edit_{table_name}_{item_id}_{field}"
                            )
                            
                            if new_value != str(value):
                                editable_fields[field] = new_value
                
                with col2:
                    st.write("**Actions:**")
                    
                    # Approval buttons
                    col_approve, col_reject = st.columns(2)
                    
                    with col_approve:
                        if st.button("✅ Approve", key=f"approve_{table_name}_{item_id}", use_container_width=True):
                            update_item_status(table_name, item_id, 'approved')
                            st.success("✅ Item approved!")
                            st.rerun()
                    
                    with col_reject:
                        if st.button("❌ Reject", key=f"reject_{table_name}_{item_id}", use_container_width=True):
                            update_item_status(table_name, item_id, 'rejected')
                            st.error("❌ Item rejected!")
                            st.rerun()
                    
                    # Update button for edited fields
                    if editable_fields:
                        if st.button("💾 Save Changes", key=f"save_{table_name}_{item_id}", use_container_width=True):
                            try:
                                update_item_data(table_name, item_id, editable_fields)
                                st.success("💾 Changes saved!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"❌ Failed to save changes: {e}")
                    
                    # Additional info
                    st.write(f"**Source:** {row.get('source_image', 'Unknown')}")
                    st.write(f"**Created:** {row.get('created_at', 'Unknown')}")
        
        st.write("---")
        
        # Summary statistics
        st.subheader("📈 Review Statistics")
        
        conn = sqlite3.connect(DB_FILE)
        
        # Get status counts for each table
        status_summary = []
        for table_name in df['table_name'].unique():
            cursor = conn.cursor()
            cursor.execute(f"""
                SELECT status, COUNT(*) as count 
                FROM {table_name} 
                GROUP BY status
            """)
            results = cursor.fetchall()
            
            for status, count in results:
                status_summary.append({
                    'Table': table_name.title(),
                    'Status': status.replace('_', ' ').title(),
                    'Count': count
                })
        
        conn.close()
        
        if status_summary:
            summary_df = pd.DataFrame(status_summary)
            st.dataframe(summary_df, use_container_width=True)
        
        # Bulk actions
        st.subheader("⚡ Bulk Actions")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("✅ Approve All Pending", use_container_width=True):
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                
                for table_name in df['table_name'].unique():
                    cursor.execute(f"UPDATE {table_name} SET status = 'approved' WHERE status = 'pending_review'")
                
                conn.commit()
                conn.close()
                st.success("✅ All pending items approved!")
                st.rerun()
        
        with col2:
            if st.button("❌ Reject All Pending", use_container_width=True):
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                
                for table_name in df['table_name'].unique():
                    cursor.execute(f"UPDATE {table_name} SET status = 'rejected' WHERE status = 'pending_review'")
                
                conn.commit()
                conn.close()
                st.error("❌ All pending items rejected!")
                st.rerun()
        
        with col3:
            if st.button("🔄 Refresh Data", use_container_width=True):
                st.rerun()