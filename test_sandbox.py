#!/usr/bin/env python3
"""
Test script to verify that the new sandbox modules can be imported and instantiated.
"""

import sys
import os

# Add the current directory to the path so we can import modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all new modules can be imported."""
    try:
        # Test database extensions
        from storage import Database
        print("✓ Database module imported successfully")
        
        # Test scanner service
        from services.scanner import ScannerService
        print("✓ ScannerService module imported successfully")
        
        # Test HID detection service
        from services.hid_detector import HIDDetectionService
        print("✓ HIDDetectionService module imported successfully")
        
        # Test UI components
        from ui.sandbox_tab import SandboxTab
        print("✓ SandboxTab module imported successfully")
        
        # Test API extensions
        from api.usb_api import USBAPIServer
        print("✓ USBAPIServer module imported successfully")
        
        # Test monitoring coordinator extensions
        from monitoring.coordinator import MonitoringCoordinator
        print("✓ MonitoringCoordinator module imported successfully")
        
        return True
        
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False

def test_instantiation():
    """Test that services can be instantiated."""
    try:
        from storage import Database
        
        # Create a temporary in-memory database for testing
        db = Database(":memory:")
        print("✓ Database instantiated successfully")
        
        # Test scanner service
        from services.scanner import ScannerService
        scanner = ScannerService(db)
        print("✓ ScannerService instantiated successfully")
        
        # Test HID detection service
        from services.hid_detector import HIDDetectionService
        hid_detector = HIDDetectionService(db)
        print("✓ HIDDetectionService instantiated successfully")
        
        return True
        
    except Exception as e:
        print(f"✗ Instantiation error: {e}")
        return False

def main():
    """Main test function."""
    print("Testing USB Sandbox Feature Modules")
    print("=" * 40)
    
    # Test imports
    print("\n1. Testing module imports...")
    if not test_imports():
        return 1
    
    # Test instantiation
    print("\n2. Testing service instantiation...")
    if not test_instantiation():
        return 1
    
    print("\n✓ All tests passed!")
    return 0

if __name__ == "__main__":
    sys.exit(main())