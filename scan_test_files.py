#!/usr/bin/env python3
"""
Script to manually scan test files and add them to the database for testing the UI.
"""

import sys
import os
import tempfile
import shutil
from pathlib import Path

# Add the current directory to the path so we can import modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def scan_test_files():
    """Scan test files and add results to database."""
    try:
        # Import required modules
        from storage import Database
        from services.scanner import ScannerService
        import time
        
        print("✓ Imported required modules")
        
        # Connect to the main database
        db = Database("keystroke_data.db")
        print("✓ Connected to main database")
        
        # Add a test USB device
        device_id = db.add_usb_device("TEST123", "0x1234", "0x5678", "Test USB Device")
        print(f"✓ Added test USB device with ID: {device_id}")
        
        # Initialize scanner service
        scanner = ScannerService(db)
        
        # Enable quarantine for testing
        scanner.quarantine_enabled = True
        scanner.quarantine_path = os.path.join(os.getcwd(), "quarantine")
        os.makedirs(scanner.quarantine_path, exist_ok=True)
        print(f"✓ Enabled quarantine at: {scanner.quarantine_path}")
        
        # Copy test files to a temporary directory to simulate USB device
        test_source_dir = os.path.join(os.getcwd(), "test_malware_samples")
        test_scan_dir = tempfile.mkdtemp(prefix="usb_scan_test_")
        print(f"✓ Created test scan directory: {test_scan_dir}")
        
        # Copy all test files
        for filename in os.listdir(test_source_dir):
            if filename.endswith(('.txt', '.bat', '.exe')):
                src = os.path.join(test_source_dir, filename)
                dst = os.path.join(test_scan_dir, filename)
                shutil.copy2(src, dst)
                print(f"  ✓ Copied {filename}")
        
        # Start scanning our test directory
        print(f"\n🔍 Starting scan of test directory: {test_scan_dir}")
        scanner.start_scan_on_mount(device_id, test_scan_dir)
        
        # Wait for scanning to complete (with timeout)
        timeout = 30  # 30 second timeout
        start_time = time.time()
        while scanner.is_scanning() and (time.time() - start_time) < timeout:
            time.sleep(1)
            print("⏳ Scanning in progress...")
        
        if scanner.is_scanning():
            print("⚠️  Scan timeout - stopping scanner")
            scanner.stop_scanning()
        else:
            print("✓ Scan completed successfully")
        
        # Check results
        results = db.get_scan_results()
        print(f"\n📊 Scan Results ({len(results)} files scanned):")
        
        infected_count = 0
        suspicious_count = 0
        clean_count = 0
        error_count = 0
        quarantined_count = 0
        
        for result in results:
            # Get just the filename for cleaner display
            filename = os.path.basename(result['path'])
            print(f"  - {filename}: {result['verdict']} (engine: {result['engine']})")
            if result['quarantine_path']:
                print(f"    → Quarantined to: {os.path.basename(result['quarantine_path'])}")
                quarantined_count += 1
            
            if result['verdict'] == 'infected':
                infected_count += 1
            elif result['verdict'] == 'suspicious':
                suspicious_count += 1
            elif result['verdict'] == 'clean':
                clean_count += 1
            elif result['verdict'] == 'error':
                error_count += 1
        
        print(f"\n📈 Final Scan Summary:")
        print(f"  Clean files: {clean_count}")
        print(f"  Suspicious files: {suspicious_count}")
        print(f"  Infected files: {infected_count}")
        print(f"  Errors: {error_count}")
        print(f"  Quarantined files: {quarantined_count}")
        
        # Check if quarantine worked
        quarantine_files = []
        if os.path.exists(scanner.quarantine_path):
            quarantine_files = os.listdir(scanner.quarantine_path)
            print(f"\n📁 Quarantine directory contains {len(quarantine_files)} files:")
            for q_file in quarantine_files:
                print(f"  - {q_file}")
        else:
            print(f"\n❌ Quarantine directory does not exist: {scanner.quarantine_path}")
        
        # Clean up test directory
        shutil.rmtree(test_scan_dir)
        print(f"\n✓ Cleaned up test directory")
        
        print("\n✅ Test files scanned and added to database!")
        print("You can now view the results in the Malware Sandbox UI.")
        return True
        
    except Exception as e:
        print(f"❌ Failed to scan test files: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main function."""
    print("Manual Test File Scanner")
    print("=" * 30)
    print("This script will:")
    print("1. Copy test files from test_malware_samples directory")
    print("2. Scan them using the malware scanner")
    print("3. Add results to the main database")
    print("4. Enable quarantine for suspicious files")
    print("5. Display scan results")
    
    print("\n" + "=" * 30)
    print("Running scan...")
    
    if scan_test_files():
        print("\n🎉 Success! Test files have been scanned and added to the database.")
        print("Restart the main application to see the results in the UI.")
    else:
        print("\n❌ Failed to scan test files.")

if __name__ == "__main__":
    main()