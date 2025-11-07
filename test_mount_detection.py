#!/usr/bin/env python3
"""
Test script to verify USB mount detection functionality.
"""

import sys
import os
import time
from datetime import datetime

# Add the current directory to the path so we can import modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_mount_detection():
    """Test that mount events are properly detected."""
    try:
        from providers.windows_provider import WindowsDeviceProvider
        from providers.base import DeviceEvent, DeviceEventType, DeviceBus
        
        print("Testing USB mount detection...")
        
        def event_callback(event: DeviceEvent):
            print(f"Event received: {event.event_type.value} - {event.device_name}")
            if event.mount_point:
                print(f"  Mount point: {event.mount_point}")
        
        # Initialize provider
        provider = WindowsDeviceProvider()
        if not provider.start(event_callback):
            print("Failed to start device provider")
            return False
        
        print("Provider started. Monitoring for 10 seconds...")
        print("Please plug in or unplug a USB drive to test mount detection.")
        
        # Monitor for 10 seconds
        time.sleep(10)
        
        provider.stop()
        print("Test completed.")
        return True
        
    except Exception as e:
        print(f"Error during test: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_mount_detection()