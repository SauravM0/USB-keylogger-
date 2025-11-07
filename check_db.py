import sqlite3
import os

def check_database():
    db_path = 'keystroke_data.db'
    
    if not os.path.exists(db_path):
        print("Database file does not exist")
        return
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        
        print("Tables in database:")
        for table in tables:
            print(f"  - {table[0]}")
            
        # Check if USB-related tables exist
        usb_tables = ['usb_devices', 'usb_file_events', 'usb_scan_results', 'security_events']
        print("\nUSB-related tables:")
        for table_name in usb_tables:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
            if cursor.fetchone():
                print(f"  ✓ {table_name} - EXISTS")
                
                # Get row count
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                    count = cursor.fetchone()[0]
                    print(f"    Rows: {count}")
                    
                    # Show sample data if table is not empty
                    if count > 0:
                        cursor.execute(f"SELECT * FROM {table_name} LIMIT 1")
                        columns = [description[0] for description in cursor.description]
                        print(f"    Columns: {columns}")
                except Exception as e:
                    print(f"    Error checking table: {e}")
            else:
                print(f"  ✗ {table_name} - MISSING")
        
        conn.close()
        
    except Exception as e:
        print(f"Error accessing database: {e}")

if __name__ == "__main__":
    check_database()