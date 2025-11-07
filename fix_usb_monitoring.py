#!/usr/bin/env python3
"""
Fix script for USB monitoring issues.
"""

import sys
import os
import subprocess
import ctypes
from pathlib import Path

def check_admin_privileges():
    """Check if the script is running with administrative privileges."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except:
        return False

def request_admin_privileges():
    """Request administrative privileges if not already running with them."""
    if check_admin_privileges():
        return True
    
    try:
        # Try to elevate privileges
        ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, " ".join(sys.argv), None, 1
        )
        return True
    except Exception as e:
        print(f"❌ Failed to request admin privileges: {e}")
        return False

def install_required_packages():
    """Install required packages for USB monitoring."""
    required_packages = [
        "pywin32",
        "wmi", 
        "psutil",
        "pyusb"
    ]
    
    print("📦 Installing required packages...")
    
    for package in required_packages:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
            print(f"✅ Installed {package}")
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install {package}: {e}")
            return False
    
    return True

def fix_database_schema():
    """Ensure database has all required tables."""
    try:
        from storage.database import Database
        
        print("🔧 Checking database schema...")
        
        # Initialize database (this will create tables if they don't exist)
        db = Database("keystroke_data.db")
        
        # Verify tables exist
        required_tables = [
            'usb_devices', 
            'usb_file_events', 
            'usb_scan_results', 
            'security_events'
        ]
        
        conn = db._get_connection()
        cursor = conn.cursor()
        
        for table_name in required_tables:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
            if not cursor.fetchone():
                print(f"❌ Missing table: {table_name}")
                return False
        
        print("✅ All required tables exist")
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Database schema error: {e}")
        return False

def start_api_server():
    """Start the API server."""
    try:
        from storage.database import Database
        from api.usb_api import USBAPIServer
        import threading
        import time
        
        print("🌐 Starting API server...")
        
        # Create database instance
        db = Database("keystroke_data.db")
        
        # Start API server in background thread
        api_server = USBAPIServer(db, host='localhost', port=8080)
        api_thread = threading.Thread(target=api_server.start, daemon=True)
        api_thread.start()
        
        # Give it a moment to start
        time.sleep(2)
        
        print("✅ API server started on http://localhost:8080")
        return api_server, api_thread
        
    except Exception as e:
        print(f"❌ Failed to start API server: {e}")
        return None, None

def test_usb_monitoring():
    """Test USB monitoring functionality."""
    try:
        from monitoring.usb_monitor import USBMonitor, has_admin_privileges
        from storage.database import Database
        
        print("🔍 Testing USB monitoring...")
        
        # Check admin privileges
        admin_status = has_admin_privileges()
        print(f"🔐 Admin privileges: {admin_status}")
        
        if not admin_status:
            print("⚠️  USB monitoring may be limited without admin privileges")
        
        # Create monitor
        monitor = USBMonitor()
        monitor.verbose = True  # Enable verbose output for debugging
        
        # Create database instance
        db = Database("keystroke_data.db")
        
        # Start monitoring with callbacks
        def device_event_callback(event_data):
            print(f"🔌 Device event: {event_data}")
            # Store in database
            try:
                device_info = event_data.get('device', {})
                device_id = db.get_or_create_usb_device(
                    serial=device_info.get('serial'),
                    vendor_id=device_info.get('vendor_id'),
                    product_id=device_info.get('product_id'),
                    name=f"{device_info.get('manufacturer', 'Unknown')} {device_info.get('product', 'Device')}"
                )
                print(f"💾 Stored device with ID: {device_id}")
            except Exception as e:
                print(f"❌ Error storing device event: {e}")
        
        def file_event_callback(event_data):
            print(f"📁 File event: {event_data}")
            # Store in database
            try:
                # This would store file events in the database
                pass
            except Exception as e:
                print(f"❌ Error storing file event: {e}")
        
        # Start monitoring
        monitor.start_monitoring(
            on_device_event=device_event_callback,
            on_file_event=file_event_callback
        )
        
        print("✅ USB monitoring started")
        print("💡 Connect a USB device to test monitoring")
        print("💡 Press Ctrl+C to stop")
        
        # Keep running for a while to test
        import time
        time.sleep(30)
        
        # Stop monitoring
        monitor.stop_monitoring()
        print("⏹️  USB monitoring stopped")
        
        return True
        
    except Exception as e:
        print(f"❌ USB monitoring test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main fix function."""
    print("=" * 60)
    print("USB Monitoring Fix Tool")
    print("=" * 60)
    
    # Check admin privileges
    if not check_admin_privileges():
        print("⚠️  This tool requires administrative privileges for full USB monitoring")
        print("💡 Requesting admin privileges...")
        if not request_admin_privileges():
            print("❌ Failed to obtain admin privileges")
            return 1
    
    # Install required packages
    if not install_required_packages():
        print("❌ Failed to install required packages")
        return 1
    
    # Fix database schema
    if not fix_database_schema():
        print("❌ Database schema issues detected")
        return 1
    
    # Start API server
    api_server, api_thread = start_api_server()
    if not api_server:
        print("❌ Failed to start API server")
        return 1
    
    # Test USB monitoring
    print("\n" + "=" * 60)
    print("Testing USB monitoring...")
    test_usb_monitoring()
    
    print("\n" + "=" * 60)
    print("🔧 Fix process completed")
    print("💡 To fully test USB monitoring:")
    print("   1. Connect a USB device")
    print("   2. Check the application UI for device events")
    print("   3. Verify data appears in database tables")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())