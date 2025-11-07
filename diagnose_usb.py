#!/usr/bin/env python3
"""
Diagnostic script to check USB monitoring functionality.
"""

import sqlite3
import os
import sys
import json
from datetime import datetime

def diagnose_database():
    """Diagnose the database for USB monitoring issues."""
    db_path = 'keystroke_data.db'
    
    if not os.path.exists(db_path):
        print("❌ Database file does not exist")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        cursor = conn.cursor()
        
        print("🔍 Checking database structure...")
        
        # Check for required USB tables
        required_tables = [
            'usb_devices', 
            'usb_file_events', 
            'usb_scan_results', 
            'security_events'
        ]
        
        missing_tables = []
        existing_tables = []
        
        for table_name in required_tables:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
            if cursor.fetchone():
                existing_tables.append(table_name)
            else:
                missing_tables.append(table_name)
        
        print(f"✅ Existing USB tables: {existing_tables}")
        if missing_tables:
            print(f"❌ Missing USB tables: {missing_tables}")
        
        # Check data in existing tables
        for table_name in existing_tables:
            cursor.execute(f"SELECT COUNT(*) as count FROM {table_name}")
            count = cursor.fetchone()['count']
            print(f"📊 {table_name}: {count} records")
            
            if count > 0:
                print(f"   Sample data from {table_name}:")
                cursor.execute(f"SELECT * FROM {table_name} ORDER BY id DESC LIMIT 1")
                row = cursor.fetchone()
                if row:
                    for key in row.keys():
                        print(f"     {key}: {row[key]}")
            else:
                print(f"   ⚠️  No data in {table_name}")
        
        conn.close()
        return len(missing_tables) == 0
        
    except Exception as e:
        print(f"❌ Error accessing database: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_api_access():
    """Check if we can access the API endpoints."""
    try:
        import urllib.request
        import json
        
        print("\n🌐 Checking API endpoints...")
        
        # Test devices endpoint
        try:
            response = urllib.request.urlopen('http://localhost:8080/api/usb/devices')
            data = json.loads(response.read())
            print(f"✅ /api/usb/devices: {len(data)} devices")
        except Exception as e:
            print(f"❌ /api/usb/devices error: {e}")
        
        # Test events endpoint
        try:
            response = urllib.request.urlopen('http://localhost:8080/api/usb/events')
            data = json.loads(response.read())
            events_count = len(data.get('events', [])) if isinstance(data, dict) else len(data)
            print(f"✅ /api/usb/events: {events_count} events")
        except Exception as e:
            print(f"❌ /api/usb/events error: {e}")
            
        # Test scan results endpoint
        try:
            response = urllib.request.urlopen('http://localhost:8080/api/scan/results')
            data = json.loads(response.read())
            results_count = len(data.get('results', [])) if isinstance(data, dict) else len(data)
            print(f"✅ /api/scan/results: {results_count} results")
        except Exception as e:
            print(f"❌ /api/scan/results error: {e}")
            
    except Exception as e:
        print(f"❌ API access error: {e}")

def main():
    """Main diagnostic function."""
    print("=" * 60)
    print("USB Monitoring Diagnostic Tool")
    print("=" * 60)
    
    # Check database
    db_ok = diagnose_database()
    
    # Check API
    check_api_access()
    
    print("\n" + "=" * 60)
    if db_ok:
        print("✅ Database structure looks good")
    else:
        print("❌ Database issues detected")
    
    print("💡 Next steps:")
    print("   1. Connect a USB device to test monitoring")
    print("   2. Check if the device appears in the UI")
    print("   3. Verify that file operations are detected")

if __name__ == "__main__":
    main()