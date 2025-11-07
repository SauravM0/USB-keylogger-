"""
USB monitoring module for detecting USB devices and monitoring data transfers.
This module uses pyusb to interface with USB devices at a low level.
"""

import usb.core
import usb.util
import threading
import time
from datetime import datetime
from typing import Optional, Callable, List, Dict
import sys
import os

# Import file monitoring
from .file_monitor import create_file_monitor, FileMonitor

# Check if we're running with administrative privileges
def has_admin_privileges() -> bool:
    """Check if the current process has administrative privileges."""
    try:
        if sys.platform == 'win32':
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        else:
            return os.geteuid() == 0
    except Exception:
        return False

def request_admin_privileges():
    """Request administrative privileges if not already running with them."""
    if has_admin_privileges():
        return True
    
    if sys.platform == 'win32':
        import ctypes
        try:
            # Try to elevate privileges
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", sys.executable, " ".join(sys.argv), None, 1
            )
            return True
        except Exception:
            return False
    else:
        print("Please run with sudo privileges for full USB monitoring capabilities.")
        return False

class USBDevice:
    """Represents a USB device with its properties."""
    
    def __init__(self, device):
        self.device = device
        self.idVendor = device.idVendor
        self.idProduct = device.idProduct
        self.manufacturer = self._get_string_descriptor(device, device.iManufacturer) if device.iManufacturer else "Unknown"
        self.product = self._get_string_descriptor(device, device.iProduct) if device.iProduct else "Unknown"
        self.serial = self._get_string_descriptor(device, device.iSerialNumber) if device.iSerialNumber else "Unknown"
        self.bus = device.bus
        self.address = device.address
        self.first_seen = datetime.now()
        self.last_seen = datetime.now()
        
    def _get_string_descriptor(self, device, index):
        """Get string descriptor from device."""
        try:
            return usb.util.get_string(device, index)
        except Exception:
            return "Unknown"
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for database storage."""
        return {
            'vendor_id': f"{self.idVendor:04x}",
            'product_id': f"{self.idProduct:04x}",
            'manufacturer': self.manufacturer,
            'product': self.product,
            'serial': self.serial,
            'bus': self.bus,
            'address': self.address,
            'first_seen': self.first_seen.isoformat(),
            'last_seen': self.last_seen.isoformat()
        }

class USBMonitor:
    """Monitors USB devices and data transfers in real-time."""
    
    def __init__(self):
        self.devices = {}
        self.monitoring = False
        self.monitor_thread = None
        self.stop_event = threading.Event()
        self.on_device_event: Optional[Callable] = None
        self.on_data_transfer: Optional[Callable] = None
        self.on_file_event: Optional[Callable] = None
        self.verbose = False
        self.file_monitor: Optional[FileMonitor] = None
        self.usb_mount_points = set()
        
    def start_monitoring(self, on_device_event: Optional[Callable] = None, 
                        on_data_transfer: Optional[Callable] = None,
                        on_file_event: Optional[Callable] = None) -> bool:
        """
        Start monitoring USB devices and data transfers.
        
        Args:
            on_device_event: Callback function for device events
            on_data_transfer: Callback function for data transfer events
            on_file_event: Callback function for file events
            
        Returns:
            True if monitoring started successfully
        """
        if not has_admin_privileges():
            print("⚠️  WARNING: Running without administrative privileges. USB monitoring may be limited.")
        
        if self.monitoring:
            return True
            
        self.on_device_event = on_device_event
        self.on_data_transfer = on_data_transfer
        self.on_file_event = on_file_event
        self.monitoring = True
        self.stop_event.clear()
        
        # Initialize file monitor if we have file event callback
        if on_file_event:
            try:
                self.file_monitor = create_file_monitor()
                self.file_monitor.set_file_event_callback(self._handle_file_event)
                # Start file monitoring in background
                file_monitor_thread = threading.Thread(target=self._start_file_monitoring, daemon=True)
                file_monitor_thread.start()
            except Exception as e:
                print(f"Error initializing file monitor: {e}")
                self.file_monitor = None
        
        # Start USB device monitoring thread
        self.monitor_thread = threading.Thread(target=self._monitor_usb_devices, daemon=True)
        self.monitor_thread.start()
        
        print("✓ USB monitoring started")
        return True
    
    def stop_monitoring(self) -> None:
        """Stop monitoring USB devices."""
        if not self.monitoring:
            return
            
        self.monitoring = False
        self.stop_event.set()
        
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        
        print("✓ USB monitoring stopped")
    
    def _monitor_usb_devices(self) -> None:
        """Monitor USB devices in a background thread."""
        known_devices = set()
        
        while not self.stop_event.is_set():
            try:
                # Scan for devices
                current_devices = set()
                devices = usb.core.find(find_all=True)
                if devices is not None:
                    for device in devices:
                        device_id = (device.bus, device.address, device.idVendor, device.idProduct)  # type: ignore
                        current_devices.add(device_id)
                        
                        # Check if new device
                        if device_id not in known_devices:
                            self._handle_new_device(device)
                
                # Check for removed devices
                removed_devices = known_devices - current_devices
                for device_id in removed_devices:
                    self._handle_removed_device(device_id)
                
                known_devices = current_devices
                
            except Exception as e:
                if self.verbose:
                    print(f"Error monitoring USB devices: {e}")
            
            # Wait before next scan
            time.sleep(2)
    
    def _handle_new_device(self, device) -> None:
        """Handle a newly connected USB device."""
        try:
            usb_device = USBDevice(device)
            device_id = (device.bus, device.address, device.idVendor, device.idProduct)  # type: ignore
            
            # Store device
            self.devices[device_id] = usb_device
            
            # Notify callback
            if self.on_device_event:
                event_data = {
                    'event_type': 'connect',
                    'timestamp': datetime.now().isoformat(),
                    'device': usb_device.to_dict()
                }
                self.on_device_event(event_data)
            
            if self.verbose:
                print(f"🔌 USB Device Connected: {usb_device.manufacturer} {usb_device.product} "
                      f"(VID:{usb_device.idVendor:04x} PID:{usb_device.idProduct:04x})")
                
        except Exception as e:
            if self.verbose:
                print(f"Error handling new USB device: {e}")
    
    def _handle_removed_device(self, device_id) -> None:
        """Handle a removed USB device."""
        try:
            if device_id in self.devices:
                usb_device = self.devices[device_id]
                
                # Notify callback
                if self.on_device_event:
                    event_data = {
                        'event_type': 'disconnect',
                        'timestamp': datetime.now().isoformat(),
                        'device': usb_device.to_dict()
                    }
                    self.on_device_event(event_data)
                
                # Remove from tracking
                del self.devices[device_id]
                
                if self.verbose:
                    print(f"🔌 USB Device Disconnected: {usb_device.manufacturer} {usb_device.product}")
                    
        except Exception as e:
            if self.verbose:
                print(f"Error handling removed USB device: {e}")
    
    def _handle_file_event(self, event_data: Dict) -> None:
        """Handle a file system event from the file monitor."""
        try:
            if self.on_file_event:
                self.on_file_event(event_data)
        except Exception as e:
            if self.verbose:
                print(f"Error handling file event: {e}")
    
    def _start_file_monitoring(self) -> None:
        """Start file monitoring in a separate thread."""
        try:
            if self.file_monitor:
                self.file_monitor.start_monitoring()
        except Exception as e:
            if self.verbose:
                print(f"Error starting file monitoring: {e}")
    
    def add_usb_mount_point(self, mount_point: str) -> None:
        """Add a USB mount point to monitor for file events."""
        if self.file_monitor:
            self.file_monitor.add_usb_mount_point(mount_point)
    
    def remove_usb_mount_point(self, mount_point: str) -> None:
        """Remove a USB mount point from file monitoring."""
        if self.file_monitor:
            self.file_monitor.remove_usb_mount_point(mount_point)
    
    def get_connected_devices(self) -> List[Dict]:
        """
        Get list of currently connected USB devices.
        
        Returns:
            List of device dictionaries
        """
        devices = []
        for usb_device in self.devices.values():
            devices.append(usb_device.to_dict())
        return devices
    
    def monitor_data_transfers(self, device_id, endpoint_address: int, 
                              direction: str = 'in', size: int = 64) -> None:
        """
        Monitor data transfers on a specific USB device endpoint.
        
        Args:
            device_id: Tuple identifying the device (bus, address, idVendor, idProduct)
            endpoint_address: Endpoint address to monitor
            direction: 'in' for device to host, 'out' for host to device
            size: Size of data to read/write
        """
        if device_id not in self.devices:
            raise ValueError("Device not found")
            
        device = self.devices[device_id].device
        endpoint = None
        
        # Find the endpoint
        try:
            for cfg in device:
                for intf in cfg:
                    for ep in intf:
                        if ep.bEndpointAddress == endpoint_address:
                            endpoint = ep
                            break
                    if endpoint:
                        break
                if endpoint:
                    break
        except Exception as e:
            print(f"Error finding endpoint: {e}")
            return
        
        if not endpoint:
            raise ValueError("Endpoint not found")
        
        # Start monitoring in a separate thread
        transfer_thread = threading.Thread(
            target=self._monitor_endpoint_transfers,
            args=(device, endpoint, direction, size),
            daemon=True
        )
        transfer_thread.start()
    
    def _monitor_endpoint_transfers(self, device, endpoint, direction: str, size: int) -> None:
        """Monitor data transfers on a specific endpoint."""
        try:
            while self.monitoring and not self.stop_event.is_set():
                try:
                    if direction == 'in':
                        # Read from device
                        data = device.read(endpoint.bEndpointAddress, size, timeout=1000)
                        transfer_type = 'read'
                    else:
                        # Write to device (dummy data for monitoring)
                        data = b'\x00' * size
                        device.write(endpoint.bEndpointAddress, data, timeout=1000)
                        transfer_type = 'write'
                    
                    # Notify callback
                    if self.on_data_transfer:
                        transfer_data = {
                            'timestamp': datetime.now().isoformat(),
                            'device_id': (device.bus, device.address, device.idVendor, device.idProduct),
                            'endpoint': endpoint.bEndpointAddress,
                            'transfer_type': transfer_type,
                            'data_size': len(data),
                            'data_preview': data[:16].hex() if data else ""
                        }
                        self.on_data_transfer(transfer_data)
                    
                    if self.verbose:
                        print(f"⇄ USB Data Transfer: {transfer_type} {len(data)} bytes "
                              f"on endpoint {endpoint.bEndpointAddress}")
                
                except usb.core.USBTimeoutError:
                    # Timeout is normal, continue monitoring
                    pass
                except Exception as e:
                    if self.verbose and "disconnected" not in str(e).lower():
                        print(f"Error monitoring USB transfer: {e}")
                
                # Small delay to prevent excessive polling
                time.sleep(0.1)
                
        except Exception as e:
            if self.verbose:
                print(f"Error in transfer monitoring thread: {e}")

def get_usb_devices() -> List[Dict]:
    """
    Get list of all currently connected USB devices.
    
    Returns:
        List of device dictionaries
    """
    devices = []
    try:
        device_list = usb.core.find(find_all=True)
        if device_list is not None:
            for device in device_list:
                try:
                    usb_device = USBDevice(device)
                    devices.append(usb_device.to_dict())
                except Exception:
                    pass
    except Exception as e:
        print(f"Error enumerating USB devices: {e}")
    
    return devices
