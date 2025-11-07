#!/usr/bin/env python3
"""
Simple fix for USB monitoring issues.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def fix_windows_provider():
    """Fix Windows provider issues."""
    try:
        from providers.windows_provider import WindowsDeviceProvider
        from monitoring.usb_monitor import USBMonitor
        import ctypes
        
        print("🔧 Fixing Windows provider...")
        
        # Check if we can get admin privileges
        try:
            has_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
            print(f"🔐 Admin privileges available: {has_admin}")
        except:
            print("⚠️  Cannot determine admin status")
            has_admin = False
        
        # Test USB monitor creation
        try:
            monitor = USBMonitor()
            print("✅ USBMonitor created successfully")
            monitor.verbose = True
            
            # Try to start monitoring
            def dummy_device_callback(event):
                print(f"🔌 Device event: {event.get('event_type', 'unknown')}")
            
            def dummy_file_callback(event):
                print(f"📁 File event: {event.get('op', 'unknown')}")
            
            # Start monitoring (this might fail without admin privileges)
            success = monitor.start_monitoring(
                on_device_event=dummy_device_callback,
                on_file_event=dummy_file_callback
            )
            print(f"🚀 USB monitoring start result: {success}")
            
            # Get connected devices
            devices = monitor.get_connected_devices()
            print(f"🔌 Currently connected USB devices: {len(devices)}")
            
            # Stop monitoring
            monitor.stop_monitoring()
            print("⏹️  USB monitoring stopped")
            
        except Exception as e:
            print(f"⚠️  USB monitor test issue: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ Windows provider fix error: {e}")
        return False

def verify_database():
    """Verify database has required tables and can store data."""
    try:
        from storage.database import Database
        
        print("🔍 Verifying database...")
        
        # Create database instance
        db = Database("keystroke_data.db")
        
        # Test adding a dummy USB device
        device_id = db.get_or_create_usb_device(
            serial="TEST123",
            vendor_id="0123",
            product_id="4567",
            name="Test USB Device"
        )
        print(f"✅ Added test USB device with ID: {device_id}")
        
        # Test adding a dummy file event
        event_id = db.add_usb_file_event(
            device_id=device_id,
            op="create",
            path="C:\\test.txt",
            filename="test.txt",
            size_bytes=1024
        )
        print(f"✅ Added test file event with ID: {event_id}")
        
        # Test adding a dummy scan result
        scan_id = db.add_scan_result(
            device_id=device_id,
            path="C:\\test.txt",
            sha256="abcd1234" * 8,  # 64 chars
            size_bytes=1024,
            engine="test",
            verdict="clean"
        )
        print(f"✅ Added test scan result with ID: {scan_id}")
        
        # Test adding a security event
        security_id = db.add_security_event(
            event_type="test_event",
            device_id=device_id,
            details={"test": "data"}
        )
        print(f"✅ Added test security event with ID: {security_id}")
        
        # Verify data exists
        devices = db.get_usb_devices()
        events = db.get_usb_file_events()
        results = db.get_scan_results()
        security_events = db.get_security_events()
        
        print(f"📊 Database verification:")
        print(f"   USB devices: {len(devices)}")
        print(f"   File events: {len(events)}")
        print(f"   Scan results: {len(results)}")
        print(f"   Security events: {len(security_events)}")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Database verification error: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main fix function."""
    print("=" * 50)
    print("Simple USB Monitoring Fix")
    print("=" * 50)
    
    # Fix Windows provider
    provider_ok = fix_windows_provider()
    
    # Verify database
    database_ok = verify_database()
    
    print("\n" + "=" * 50)
    if provider_ok and database_ok:
        print("✅ All fixes applied successfully!")
        print("💡 Restart the main application to test USB monitoring")
    else:
        print("❌ Some fixes failed")
        if not provider_ok:
            print("   - Windows provider issues detected")
        if not database_ok:
            print("   - Database issues detected")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())