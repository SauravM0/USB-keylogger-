#!/usr/bin/env python3
"""
Manual scan test script to verify scanning functionality.
"""

import sys
import os

# Add the current directory to the path so we can import modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def manual_scan():
    """Manually trigger a scan of a USB device."""
    try:
        from storage import Database
        from services.scanner import ScannerService
        
        # Initialize database and scanner
        db = Database()
        scanner = ScannerService(db)
        
        # Get the first USB device from the database
        devices = db.get_all_devices()
        usb_devices = [d for d in devices if d['bus'] == 'usb']
        
        if not usb_devices:
            print("No USB devices found in database.")
            return False
        
        # Use the first USB device
        device = usb_devices[0]
        device_id = device['id']
        device_name = device['name']
        
        print(f"Found USB device: {device_name} (ID: {device_id})")
        
        # Ask user for mount point
        mount_point = input("Enter mount point to scan (e.g., D:\\): ").strip()
        if not mount_point:
            print("No mount point provided.")
            return False
        
        # Check if mount point exists
        if not os.path.exists(mount_point):
            print(f"Mount point {mount_point} does not exist.")
            return False
        
        print(f"Starting manual scan of {device_name} at {mount_point}...")
        scanner.manual_scan(device_id, mount_point)
        
        # Wait a bit for scanning to complete
        import time
        time.sleep(5)
        
        # Check results
        results = db.get_scan_results(device_id=device_id)
        print(f"Scan completed. Found {len(results)} results:")
        for result in results:
            print(f"  {result['path']}: {result['verdict']}")
        
        return True
        
    except Exception as e:
        print(f"Error during manual scan: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    manual_scan()