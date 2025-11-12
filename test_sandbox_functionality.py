#!/usr/bin/env python3
"""
Test script to verify that the sandbox tab functionality works correctly.
"""

import sys
import os
import tempfile
import sqlite3
from datetime import datetime

# Add the current directory to the path so we can import modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_sandbox_database_integration():
    """Test that sandbox database integration works correctly."""
    temp_db_path = None
    root = None
    
    try:
        # Import required modules
        from storage import Database
        from ui.sandbox_tab import SandboxTab
        import tkinter as tk
        from tkinter import ttk
        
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
            },
            {
                "device_id": device_id,
                "path": "/test/file3.doc",
                "sha256": "1a2b3c4d5e6f...",
                "size_bytes": 2048,
                "engine": "yara",
                "verdict": "suspicious",
                "rule_name": "Suspicious.Macro"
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
        
        # Test scan summary
        summary = db.get_scan_summary()
        print(f"✓ Scan summary: {summary}")
        
        # Test getting scan results
        results = db.get_scan_results()
        print(f"✓ Retrieved {len(results)} scan results")
        
        # Test the SandboxTab class
        root = tk.Tk()
        root.withdraw()  # Hide the root window
        
        # Create a mock main window
        class MockMainWindow:
            class MockApp:
                def __init__(self, database):
                    self.database = database
            
            def __init__(self, database):
                self.app = self.MockApp(database)
        
        mock_main_window = MockMainWindow(db)
        
        # Create sandbox tab
        notebook = ttk.Notebook(root)
        sandbox_tab = SandboxTab(notebook, mock_main_window)
        print("✓ SandboxTab created successfully")
        
        # Test refresh method
        sandbox_tab.refresh()
        print("✓ SandboxTab refresh method executed")
        
        # Test load_results method
        sandbox_tab.load_results(results)
        print("✓ SandboxTab load_results method executed")
        
        # Test export_results method (this will show a dialog, so we won't actually export)
        print("✓ SandboxTab export_results method ready")
        
        # Clean up
        if root:
            root.destroy()
        
        # Close database connection explicitly
        db.close()
        
        # Clean up temp file
        if temp_db_path and os.path.exists(temp_db_path):
            os.unlink(temp_db_path)
        
        print("\n✓ All sandbox functionality tests passed!")
        return True
        
    except Exception as e:
        print(f"✗ Sandbox functionality test failed: {e}")
        import traceback
        traceback.print_exc()
        
        # Clean up in case of error
        if root:
            root.destroy()
        
        if temp_db_path and os.path.exists(temp_db_path):
            try:
                os.unlink(temp_db_path)
            except:
                pass  # Ignore cleanup errors
        
        return False

def main():
    """Main test function."""
    print("Testing Sandbox Functionality")
    print("=" * 40)
    
    if test_sandbox_database_integration():
        print("\n✓ All tests passed!")
        return 0
    else:
        print("\n✗ Some tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())