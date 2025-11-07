#!/usr/bin/env python3
"""
Test script to check Windows provider functionality.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_windows_provider():
    """Test Windows provider functionality."""
    print("Testing Windows provider...")
    
    try:
        from providers.windows_provider import WindowsDeviceProvider
        from providers.base import DeviceEvent
        
        print("✅ WindowsDeviceProvider imported successfully")
        
        # Create provider instance
        provider = WindowsDeviceProvider()
        print("✅ WindowsDeviceProvider instantiated successfully")
        
        # Check capabilities
        capabilities = provider.get_capabilities()
        print(f"📋 Provider capabilities: {capabilities}")
        
        # Test starting provider
        def dummy_callback(event):
            print(f"📥 Event received: {event}")
        
        result = provider.start(dummy_callback)
        print(f"🚀 Provider start result: {result}")
        
        # Check if running
        print(f"🔄 Provider running status: {provider.is_running()}")
        
        # Get connected devices
        devices = provider.get_connected_devices()
        print(f"🔌 Connected devices: {len(devices)}")
        for device in devices[:3]:  # Show first 3 devices
            print(f"   - {device}")
        
        # Stop provider
        provider.stop()
        print("⏹️  Provider stopped")
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("💡 Make sure required Windows modules are installed:")
        print("   pip install pywin32 wmi psutil")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

def test_usb_monitor():
    """Test USB monitor functionality."""
    print("\nTesting USB monitor...")
    
    try:
        from monitoring.usb_monitor import USBMonitor, has_admin_privileges
        
        print("✅ USBMonitor imported successfully")
        
        # Check admin privileges
        admin_status = has_admin_privileges()
        print(f"🔐 Admin privileges: {admin_status}")
        
        # Create monitor instance
        monitor = USBMonitor()
        print("✅ USBMonitor instantiated successfully")
        
        # Get connected devices
        devices = monitor.get_connected_devices()
        print(f"🔌 Connected USB devices: {len(devices)}")
        for device in devices[:3]:  # Show first 3 devices
            print(f"   - {device}")
        
        print("💡 USB monitor is working but not actively monitoring")
        print("💡 To actively monitor, you need to call start_monitoring()")
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("💡 USB monitoring requires pyusb library:")
        print("   pip install pyusb")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("=" * 50)
    print("Windows Provider Test")
    print("=" * 50)
    
    test_windows_provider()
    test_usb_monitor()
    
    print("\n" + "=" * 50)
    print("Test completed")