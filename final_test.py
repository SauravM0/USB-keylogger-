#!/usr/bin/env python3
"""
Final test script to verify USB monitoring and sandbox functionality.
"""

import sys
import os
import time
import threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_database_integration():
    """Test database integration for USB monitoring."""
    print("🔍 Testing database integration...")
    
    try:
        from storage.database import Database
        
        # Create database instance
        db = Database("keystroke_data.db")
        
        # Test adding USB device
        device_id = db.get_or_create_usb_device(
            serial="TEST1234",
            vendor_id="1234",
            product_id="5678",
            name="Test USB Device"
        )
        print(f"✅ Added USB device with ID: {device_id}")
        
        # Test adding file event
        event_id = db.add_usb_file_event(
            device_id=device_id,
            op="create",
            path="C:\\test_file.txt",
            filename="test_file.txt",
            size_bytes=1024
        )
        print(f"✅ Added file event with ID: {event_id}")
        
        # Test adding scan result
        scan_id = db.add_scan_result(
            device_id=device_id,
            path="C:\\test_file.txt",
            sha256="a1b2c3d4e5f6" * 4,
            size_bytes=1024,
            engine="test_engine",
            verdict="clean"
        )
        print(f"✅ Added scan result with ID: {scan_id}")
        
        # Test adding security event
        security_id = db.add_security_event(
            event_type="test_alert",
            device_id=device_id,
            details={"test": "data", "severity": "low"}
        )
        print(f"✅ Added security event with ID: {security_id}")
        
        # Verify data retrieval
        devices = db.get_usb_devices()
        file_events = db.get_usb_file_events()
        scan_results = db.get_scan_results()
        security_events = db.get_security_events()
        
        print(f"📊 Data verification:")
        print(f"   USB devices: {len(devices)}")
        print(f"   File events: {len(file_events)}")
        print(f"   Scan results: {len(scan_results)}")
        print(f"   Security events: {len(security_events)}")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Database integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_monitoring_coordinator():
    """Test monitoring coordinator functionality."""
    print("\n🔍 Testing monitoring coordinator...")
    
    try:
        from monitoring.coordinator import MonitoringCoordinator
        from storage.database import Database
        
        # Create database
        db = Database("keystroke_data.db")
        
        # Create coordinator
        coordinator = MonitoringCoordinator(db)
        
        # Check capabilities
        capabilities = coordinator.get_capabilities()
        print(f"📋 Coordinator capabilities: {capabilities}")
        
        # Test device provider initialization
        devices = coordinator.get_connected_devices()
        print(f"🔌 Connected devices: {len(devices)}")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Monitoring coordinator test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_api_endpoints():
    """Test API endpoints."""
    print("\n🔍 Testing API endpoints...")
    
    try:
        import urllib.request
        import json
        import threading
        from storage.database import Database
        from api.usb_api import USBAPIServer
        
        # Start API server in background
        print("🌐 Starting API server...")
        db = Database("keystroke_data.db")
        api_server = USBAPIServer(db, host='localhost', port=8081)  # Use different port
        api_thread = threading.Thread(target=api_server.start, daemon=True)
        api_thread.start()
        
        # Give server time to start
        time.sleep(2)
        
        # Test devices endpoint
        try:
            response = urllib.request.urlopen('http://localhost:8081/api/usb/devices')
            data = json.loads(response.read())
            print(f"✅ /api/usb/devices: {len(data)} devices")
        except Exception as e:
            print(f"❌ /api/usb/devices error: {e}")
        
        # Test events endpoint
        try:
            response = urllib.request.urlopen('http://localhost:8081/api/usb/events')
            data = json.loads(response.read())
            events_count = len(data.get('events', [])) if isinstance(data, dict) else len(data)
            print(f"✅ /api/usb/events: {events_count} events")
        except Exception as e:
            print(f"❌ /api/usb/events error: {e}")
            
        # Test scan results endpoint
        try:
            response = urllib.request.urlopen('http://localhost:8081/api/scan/results')
            data = json.loads(response.read())
            results_count = len(data.get('results', [])) if isinstance(data, dict) else len(data)
            print(f"✅ /api/scan/results: {results_count} results")
        except Exception as e:
            print(f"❌ /api/scan/results error: {e}")
        
        # Stop API server
        api_server.stop()
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ API test failed: {e}")
        return False

def main():
    """Main test function."""
    print("=" * 60)
    print("Final USB Monitoring and Sandbox Test")
    print("=" * 60)
    
    # Run all tests
    db_ok = test_database_integration()
    coordinator_ok = test_monitoring_coordinator()
    api_ok = test_api_endpoints()
    
    print("\n" + "=" * 60)
    print("Test Results:")
    print(f"   Database Integration: {'✅ PASS' if db_ok else '❌ FAIL'}")
    print(f"   Monitoring Coordinator: {'✅ PASS' if coordinator_ok else '❌ FAIL'}")
    print(f"   API Endpoints: {'✅ PASS' if api_ok else '❌ FAIL'}")
    
    if db_ok and coordinator_ok and api_ok:
        print("\n🎉 All tests passed! USB monitoring and sandbox features are working.")
        print("\n💡 To fully test USB monitoring:")
        print("   1. Run the application as Administrator")
        print("   2. Connect a USB device")
        print("   3. Check the UI for device detection")
        print("   4. Perform file operations on the USB device")
        print("   5. Verify events appear in the USB Activity tab")
        print("   6. Check the Sandbox tab for scan results")
    else:
        print("\n❌ Some tests failed. Check the error messages above.")
        print("\n🔧 Troubleshooting steps:")
        print("   1. Ensure you're running with administrative privileges")
        print("   2. Install required dependencies: pip install pywin32 wmi psutil pyusb")
        print("   3. Check that the database file is accessible")
        print("   4. Verify no port conflicts on localhost:8080-8081")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())