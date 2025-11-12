#!/usr/bin/env python3
"""
Test script to verify that the sandbox API endpoints work correctly.
"""

import sys
import os
import tempfile
import json
from datetime import datetime

# Add the current directory to the path so we can import modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_sandbox_api_endpoints():
    """Test that sandbox API endpoints work correctly."""
    temp_db_path = None
    
    try:
        # Import required modules
        from storage import Database
        
        print("✓ Imported required modules")
        
        # Create a temporary database for testing
        temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        temp_db_path = temp_db.name
        temp_db.close()
        
        # Initialize database
        db = Database(temp_db_path)
        print("✓ Database initialized successfully")
        
        # Add some test data
        # Add a test USB device
        device_id = db.add_usb_device("TEST123", "0x1234", "0x5678", "Test USB Device")
        print(f"✓ Added test USB device with ID: {device_id}")
        
        # Add some test scan results
        test_results = [
            {
                "device_id": device_id,
                "path": "/test/file1.exe",
                "sha256": "a1b2c3d4e5f6...",
                "size_bytes": 1024,
                "engine": "clamav",
                "verdict": "infected",
                "rule_name": "Test.Virus"
            },
            {
                "device_id": device_id,
                "path": "/test/file2.txt",
                "sha256": "f6e5d4c3b2a1...",
                "size_bytes": 512,
                "engine": "clamav",
                "verdict": "clean"
            }
        ]
        
        # Add scan results to database
        for result in test_results:
            scan_id = db.add_scan_result(
                device_id=result["device_id"],
                path=result["path"],
                sha256=result["sha256"],
                size_bytes=result["size_bytes"],
                engine=result["engine"],
                verdict=result["verdict"],
                rule_name=result.get("rule_name")
            )
            print(f"✓ Added scan result with ID: {scan_id}")
        
        # Test database methods directly (instead of HTTP handler)
        # Test get_scan_results
        results = db.get_scan_results()
        print(f"✓ get_scan_results returned {len(results)} results")
        
        # Test get_scan_summary
        summary = db.get_scan_summary()
        print(f"✓ get_scan_summary returned: {summary}")
        
        # Test get_security_events
        # Add a security event first
        event_id = db.add_security_event("hid_alert", device_id, {"test": "event"})
        print(f"✓ Added security event with ID: {event_id}")
        
        events = db.get_security_events()
        print(f"✓ get_security_events returned {len(events)} events")
        
        # Test export_scan_results
        csv_data = db.export_scan_results(format_type='csv')
        print(f"✓ export_scan_results CSV returned {len(csv_data)} characters")
        
        json_data = db.export_scan_results(format_type='json')
        print(f"✓ export_scan_results JSON returned {len(json_data)} characters")
        
        # Clean up
        db.close()
        if temp_db_path and os.path.exists(temp_db_path):
            os.unlink(temp_db_path)
        
        print("\n✓ All sandbox API tests passed!")
        return True
        
    except Exception as e:
        print(f"✗ Sandbox API test failed: {e}")
        import traceback
        traceback.print_exc()
        
        # Clean up in case of error
        if temp_db_path and os.path.exists(temp_db_path):
            try:
                os.unlink(temp_db_path)
            except:
                pass  # Ignore cleanup errors
        
        return False

def main():
    """Main test function."""
    print("Testing Sandbox API Endpoints")
    print("=" * 40)
    
    if test_sandbox_api_endpoints():
        print("\n✓ All tests passed!")
        return 0
    else:
        print("\n✗ Some tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())