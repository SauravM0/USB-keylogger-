"""
Windows-specific provider for session and device monitoring.
Uses Windows Event Log, WMI, and Win32 APIs.
"""

import sys
import threading
import time
import json
from datetime import datetime
from typing import Optional, Callable, Dict, List

# Try to import required modules
try:
    import win32evtlog  # type: ignore
    import wmi  # type: ignore
    import psutil  # type: ignore
    import pythoncom  # type: ignore
    HAS_WIN32_MODULES = True
except ImportError:
    HAS_WIN32_MODULES = False

# Try to import USB monitoring module
try:
    from monitoring.usb_monitor import USBMonitor, has_admin_privileges
    HAS_USB_MONITOR = True
except ImportError:
    HAS_USB_MONITOR = False
    USBMonitor = None
    has_admin_privileges = None  # type: ignore

from .base import (
    SessionProvider, DeviceProvider, SystemEvent, DeviceEvent,
    EventType, SessionSource, DeviceEventType, DeviceBus
)

# Define provider classes
if sys.platform == 'win32' and HAS_WIN32_MODULES:
    class WindowsSessionProvider(SessionProvider):  # type: ignore
        """Windows session monitoring using Event Log."""
        
        # Event IDs for Windows Security Log
        EVENT_LOGON = 4624
        EVENT_LOGOFF = 4634
        EVENT_LOCK = 4800
        EVENT_UNLOCK = 4801
        
        # Logon types
        LOGON_TYPES = {
            2: SessionSource.CONSOLE,   # Interactive
            3: SessionSource.OTHER,      # Network
            4: SessionSource.OTHER,      # Batch
            5: SessionSource.OTHER,      # Service
            7: SessionSource.CONSOLE,    # Unlock
            8: SessionSource.OTHER,      # NetworkCleartext
            9: SessionSource.OTHER,      # NewCredentials
            10: SessionSource.RDP,       # RemoteInteractive
            11: SessionSource.OTHER,     # CachedInteractive
        }
        
        def __init__(self):
            """Initialize Windows session provider."""
            super().__init__()
            self._monitor_thread: Optional[threading.Thread] = None
            self._stop_event = threading.Event()
            self._last_record_number = 0
        
        def start(self, callback: Callable[[SystemEvent], None]) -> bool:
            """Start monitoring Windows Event Log for session events."""
            if self._running:
                return True
            
            self._callback = callback
            self._running = True
            self._stop_event.clear()
            
            # Get current record number to start from
            try:
                hand = win32evtlog.OpenEventLog(None, "Security")  # type: ignore
                self._last_record_number = win32evtlog.GetNumberOfEventLogRecords(hand)  # type: ignore
                win32evtlog.CloseEventLog(hand)  # type: ignore
            except Exception as e:
                print(f"Warning: Could not get event log position: {e}")
                self._last_record_number = 0
            
            # Start monitoring thread
            self._monitor_thread = threading.Thread(target=self._monitor_events, daemon=True)
            self._monitor_thread.start()
            
            return True
        
        def stop(self) -> None:
            """Stop monitoring."""
            if not self._running:
                return
            
            self._running = False
            self._stop_event.set()
            
            if self._monitor_thread:
                self._monitor_thread.join(timeout=5)
        
        def _monitor_events(self) -> None:
            """Monitor Windows Event Log in background thread."""
            while not self._stop_event.is_set():
                try:
                    self._check_events()
                except Exception as e:
                    print(f"Error monitoring Windows events: {e}")
                
                # Poll every 2 seconds
                time.sleep(2)
        
        def _check_events(self) -> None:
            """Check for new security events."""
            try:
                hand = win32evtlog.OpenEventLog(None, "Security")  # type: ignore
                flags = win32evtlog.EVENTLOG_FORWARDS_READ | win32evtlog.EVENTLOG_SEQUENTIAL_READ  # type: ignore
                
                events = win32evtlog.ReadEventLog(hand, flags, self._last_record_number)  # type: ignore
                
                for event in events:
                    if event.RecordNumber > self._last_record_number:
                        self._last_record_number = event.RecordNumber
                    
                    # Process relevant events
                    if event.EventID in [self.EVENT_LOGON, self.EVENT_LOGOFF, 
                                        self.EVENT_LOCK, self.EVENT_UNLOCK]:
                        self._process_event(event)
                
                win32evtlog.CloseEventLog(hand)  # type: ignore
            
            except Exception as e:
                # This might fail if running without admin rights
                # Silently ignore and try again later
                pass
        
        def _process_event(self, event) -> None:
            """Process a Windows security event."""
            try:
                event_id = event.EventID
                
                # Determine event type
                if event_id == self.EVENT_LOGON:
                    event_type = EventType.LOGIN
                elif event_id == self.EVENT_LOGOFF:
                    event_type = EventType.LOGOUT
                elif event_id == self.EVENT_LOCK:
                    event_type = EventType.LOCK
                elif event_id == self.EVENT_UNLOCK:
                    event_type = EventType.UNLOCK
                else:
                    return
                
                # Parse event data
                username = "Unknown"
                logon_type = 0
                remote_host = None
                
                # Event string data contains the information
                if event.StringInserts:
                    strings = event.StringInserts
                    if len(strings) > 5:
                        username = strings[5] if strings[5] else "Unknown"
                    if len(strings) > 8 and event_id == self.EVENT_LOGON:
                        try:
                            logon_type = int(strings[8])
                        except (ValueError, TypeError):
                            pass
                    if len(strings) > 18 and event_id == self.EVENT_LOGON:
                        remote_host = strings[18] if strings[18] and strings[18] != '-' else None
                
                # Determine session source
                session_source = self.LOGON_TYPES.get(logon_type, SessionSource.OTHER)
                
                # Create system event
                sys_event = SystemEvent(
                    timestamp=datetime.fromtimestamp(event.TimeGenerated.timestamp()),
                    event_type=event_type,
                    user=username,
                    session_source=session_source,
                    remote_host=remote_host,
                    session_id=str(event.RecordNumber),
                    raw_metadata={
                        'event_id': event_id,
                        'logon_type': logon_type,
                        'computer': event.ComputerName,
                    }
                )
                
                # Call callback
                if self._callback:
                    self._callback(sys_event)
            
            except Exception as e:
                print(f"Error processing event: {e}")
        
        def get_current_sessions(self) -> List[Dict]:
            """Get currently logged-in users."""
            sessions = []
            
            try:
                # Use psutil to get current users
                users = psutil.users()  # type: ignore
                for user in users:
                    sessions.append({
                        'user': user.name,
                        'host': user.host or 'local',
                        'started': datetime.fromtimestamp(user.started).isoformat(),
                        'terminal': user.terminal or 'console',
                    })
            except Exception as e:
                print(f"Error getting current sessions: {e}")
            
            return sessions
        
        def get_capabilities(self) -> Dict[str, bool]:
            """Get Windows provider capabilities."""
            return {
                'session_monitoring': True,
                'login_logout': True,
                'lock_unlock': True,
                'rdp_detection': True,
                'ssh_detection': False,  # Not directly available
                'remote_host': True,
            }
    
    
    class WindowsDeviceProvider(DeviceProvider):  # type: ignore
        """Windows device monitoring using WMI and USB monitoring."""
        
        def _scan_devices(self, is_initial: bool = False) -> None:
            """Scan for device changes."""
            try:
                current_devices = set()
                current_mounts = set()
                
                # Query USB devices
                if self._wmi is not None:
                    for usb in self._wmi.Win32_USBControllerDevice():
                        try:
                            device_path = usb.Dependent.DeviceID
                            current_devices.add(device_path)
                            
                            # Check if new device
                            if not is_initial and device_path not in self._known_devices:
                                self._process_usb_device(usb.Dependent, DeviceEventType.ATTACH)
                        except Exception:
                            pass
                
                # Detect removed devices
                if not is_initial:
                    removed = self._known_devices - current_devices
                    for device_id in removed:
                        # Create detach event
                        event = DeviceEvent(
                            timestamp=datetime.now(),
                            event_type=DeviceEventType.DETACH,
                            bus=DeviceBus.USB,
                            device_name=device_id,
                            raw_metadata={'device_id': device_id}
                        )
                        if self._callback:
                            self._callback(event)
                
                self._known_devices = current_devices
                
                # Check for mounted USB drives
                self._check_usb_mounts(is_initial)
            
            except Exception as e:
                print(f"Error scanning devices: {e}")
        
        def _check_usb_mounts(self, is_initial: bool = False) -> None:
            """Check for mounted USB drives and generate mount events."""
            try:
                import win32file
                
                # Get current removable drives
                current_removable_drives = set()
                drives_list = win32file.GetLogicalDrives()
                for i in range(26):
                    if drives_list & (1 << i):
                        drive_letter = f"{chr(65 + i)}:\\"
                        drive_type = win32file.GetDriveType(drive_letter)
                        if drive_type == 2:  # Removable Disk
                            current_removable_drives.add(drive_letter)
                
                # Check for new mounts
                if not is_initial:
                    new_mounts = current_removable_drives - self._known_mounts
                    for mount_point in new_mounts:
                        # Create mount event
                        event = DeviceEvent(
                            timestamp=datetime.now(),
                            event_type=DeviceEventType.MOUNT,
                            bus=DeviceBus.USB,
                            device_name=f"USB Drive ({mount_point})",
                            mount_point=mount_point,
                            raw_metadata={'mount_point': mount_point}
                        )
                        if self._callback:
                            self._callback(event)
                
                # Check for unmounts
                if not is_initial:
                    removed_mounts = self._known_mounts - current_removable_drives
                    for mount_point in removed_mounts:
                        # Create unmount event
                        event = DeviceEvent(
                            timestamp=datetime.now(),
                            event_type=DeviceEventType.UNMOUNT,
                            bus=DeviceBus.USB,
                            device_name=f"USB Drive ({mount_point})",
                            mount_point=mount_point,
                            raw_metadata={'mount_point': mount_point}
                        )
                        if self._callback:
                            self._callback(event)
                
                self._known_mounts = current_removable_drives
                
            except Exception as e:
                print(f"Error checking USB mounts: {e}")
        
        def __init__(self):
            """Initialize Windows device provider."""
            super().__init__()
            self._monitor_thread: Optional[threading.Thread] = None
            self._stop_event = threading.Event()
            self._known_devices = set()
            self._known_mounts = set()  # Track mounted USB drives
            self._wmi = None
            self._usb_monitor: Optional[USBMonitor] = None  # type: ignore
            self._usb_monitoring = False
        
        def start(self, callback: Callable[[DeviceEvent], None]) -> bool:
            """Start monitoring Windows device changes."""
            if self._running:
                return True
            
            self._callback = callback
            self._running = True
            self._stop_event.clear()
            
            # Initialize USB monitor if available
            if HAS_USB_MONITOR and USBMonitor is not None:
                try:
                    self._usb_monitor = USBMonitor()
                    if self._usb_monitor is not None:
                        self._usb_monitor.verbose = False  # Set to True for debugging
                    self._usb_monitoring = True
                except Exception as e:
                    print(f"Warning: Could not initialize USB monitor: {e}")
                    self._usb_monitor = None
            
            # Start monitoring thread (WMI will be initialized in the thread)
            self._monitor_thread = threading.Thread(target=self._monitor_devices, daemon=True)
            self._monitor_thread.start()
            
            return True
        
        def stop(self) -> None:
            """Stop monitoring."""
            if not self._running:
                return
            
            self._running = False
            self._stop_event.set()
            
            # Stop USB monitoring
            if self._usb_monitor and self._usb_monitoring:
                self._usb_monitor.stop_monitoring()
            
            if self._monitor_thread:
                self._monitor_thread.join(timeout=5)
        
        def _monitor_devices(self) -> None:
            """Monitor device changes in background thread."""
            # Initialize COM in this thread
            pythoncom.CoInitialize()  # type: ignore
            
            try:
                # Initialize WMI in this thread
                self._wmi = wmi.WMI()  # type: ignore
                
                # Start USB monitoring if available
                if self._usb_monitor and self._usb_monitoring:
                    self._usb_monitor.start_monitoring(
                        on_device_event=self._handle_usb_device_event,
                        on_data_transfer=self._handle_usb_data_transfer,
                        on_file_event=self._handle_usb_file_event  # Add file event callback
                    )
                
                # Initial scan
                self._scan_devices(is_initial=True)
                
                # Monitor loop
                while not self._stop_event.is_set():
                    try:
                        self._scan_devices(is_initial=False)
                    except Exception as e:
                        print(f"Error monitoring devices: {e}")
                    
                    # Poll every 3 seconds
                    time.sleep(3)
            
            except Exception as e:
                print(f"Error initializing WMI in monitoring thread: {e}")
            
            finally:
                # Uninitialize COM when done
                pythoncom.CoUninitialize()  # type: ignore
        
        def _handle_usb_device_event(self, event_data: Dict) -> None:
            """Handle USB device events from USB monitor."""
            try:
                device_info = event_data.get('device', {})
                event_type_str = event_data.get('event_type', 'connect')
                
                # Convert event type
                if event_type_str == 'connect':
                    event_type = DeviceEventType.ATTACH
                elif event_type_str == 'disconnect':
                    event_type = DeviceEventType.DETACH
                else:
                    event_type = DeviceEventType.ATTACH
                
                # Create device event
                device_event = DeviceEvent(
                    timestamp=datetime.fromisoformat(event_data['timestamp'].replace('Z', '+00:00')) 
                              if 'timestamp' in event_data else datetime.now(),
                    event_type=event_type,
                    bus=DeviceBus.USB,
                    vendor_id=device_info.get('vendor_id'),
                    product_id=device_info.get('product_id'),
                    serial=device_info.get('serial'),
                    device_name=f"{device_info.get('manufacturer', 'Unknown')} {device_info.get('product', 'Device')}",
                    device_class="USB Device",
                    raw_metadata={
                        'source': 'usb_monitor',
                        'bus_number': device_info.get('bus'),
                        'address': device_info.get('address'),
                        'first_seen': device_info.get('first_seen'),
                        'last_seen': device_info.get('last_seen')
                    }
                )
                
                # Call callback
                if self._callback:
                    self._callback(device_event)
                
                # Print to console if verbose
                if self._usb_monitor and self._usb_monitor.verbose:
                    print(f"🔌 USB Event: {event_type.value} - {device_event.device_name}")
            
            except Exception as e:
                print(f"Error handling USB device event: {e}")
        
        def _handle_usb_data_transfer(self, transfer_data: Dict) -> None:
            """Handle USB data transfer events and store in database."""
            try:
                # Store USB data transfer in database
                device_info = transfer_data.get('device_id', (0, 0, 0, 0))
                if isinstance(device_info, tuple) and len(device_info) >= 4:
                    # Create or get device ID
                    vendor_id = f"{device_info[2]:04x}" if device_info[2] else None
                    product_id = f"{device_info[3]:04x}" if device_info[3] else None
                    
                    # For now, we'll use a placeholder device since we don't have full device info
                    # In a real implementation, we would correlate this with device events
                    pass
                
                # This method would be called when USB data transfers are detected
                if self._usb_monitor and hasattr(self._usb_monitor, 'verbose') and self._usb_monitor.verbose:
                    print(f"⇄ USB Data Transfer: {transfer_data.get('transfer_type')} "
                          f"{transfer_data.get('data_size')} bytes")
            
            except Exception as e:
                print(f"Error handling USB data transfer: {e}")
        
        def _handle_usb_file_event(self, event_data: Dict) -> None:
            """Handle USB file events from the file monitor."""
            try:
                # Forward to main callback if registered
                if self._callback:
                    # Create a device event for the file operation
                    from .base import DeviceEvent, DeviceEventType, DeviceBus
                    
                    file_event = DeviceEvent(
                        timestamp=datetime.now(),
                        event_type=DeviceEventType.MOUNT,  # Use MOUNT for file operations
                        bus=DeviceBus.USB,
                        device_name=f"USB Drive ({event_data.get('path', 'Unknown')})",
                        raw_metadata=event_data
                    )
                    
                    self._callback(file_event)
                
                # Print to console if verbose
                if self._usb_monitor and self._usb_monitor.verbose:
                    print(f"📁 USB File Event: {event_data.get('op')} {event_data.get('filename')}")
            
            except Exception as e:
                print(f"Error handling USB file event: {e}")
        
        def _process_usb_device(self, device, event_type: DeviceEventType) -> None:
            """Process a USB device event."""
            try:
                device_id = getattr(device, 'DeviceID', 'Unknown')
                name = getattr(device, 'Caption', 'Unknown Device')
                description = getattr(device, 'Description', '')
                
                # Try to extract VID/PID from device ID
                vendor_id = None
                product_id = None
                if 'VID_' in device_id:
                    try:
                        vid_start = device_id.index('VID_') + 4
                        vendor_id = device_id[vid_start:vid_start+4]
                    except Exception:
                        pass
                if 'PID_' in device_id:
                    try:
                        pid_start = device_id.index('PID_') + 4
                        product_id = device_id[pid_start:pid_start+4]
                    except Exception:
                        pass
                
                event = DeviceEvent(
                    timestamp=datetime.now(),
                    event_type=event_type,
                    bus=DeviceBus.USB,
                    vendor_id=vendor_id,
                    product_id=product_id,
                    device_name=name,
                    raw_metadata={
                        'device_id': device_id,
                        'description': description,
                    }
                )
                
                if self._callback:
                    self._callback(event)
            
            except Exception as e:
                print(f"Error processing USB device: {e}")
        
        def get_connected_devices(self) -> List[Dict]:
            """Get currently connected devices."""
            devices = []
            
            try:
                # Initialize COM for this thread if needed
                pythoncom.CoInitialize()  # type: ignore
                
                try:
                    # Create new WMI instance for this call
                    wmi_conn = wmi.WMI()  # type: ignore
                    
                    # Get USB devices
                    for usb in wmi_conn.Win32_USBControllerDevice():
                        try:
                            dep = usb.Dependent
                            devices.append({
                                'bus': 'usb',
                                'name': getattr(dep, 'Caption', 'Unknown'),
                                'device_id': getattr(dep, 'DeviceID', 'Unknown'),
                                'description': getattr(dep, 'Description', ''),
                            })
                        except Exception:
                            pass
                    
                    # Get disk drives
                    for disk in wmi_conn.Win32_DiskDrive():
                        try:
                            if 'USB' in disk.InterfaceType or 'USB' in str(disk.PNPDeviceID):
                                devices.append({
                                    'bus': 'usb',
                                    'name': disk.Caption,
                                    'device_id': disk.PNPDeviceID,
                                    'size': disk.Size,
                                    'interface': disk.InterfaceType,
                                })
                        except Exception:
                            pass
                    
                    # Add devices from USB monitor if available
                    if self._usb_monitor:
                        usb_devices = self._usb_monitor.get_connected_devices()
                        for usb_device in usb_devices:
                            devices.append({
                                'bus': 'usb',
                                'name': f"{usb_device.get('manufacturer', 'Unknown')} {usb_device.get('product', 'Device')}",
                                'device_id': f"VID_{usb_device.get('vendor_id')} PID_{usb_device.get('product_id')}",
                                'vendor_id': usb_device.get('vendor_id'),
                                'product_id': usb_device.get('product_id'),
                                'serial': usb_device.get('serial'),
                                'source': 'usb_monitor'
                            })
                
                finally:
                    pythoncom.CoUninitialize()  # type: ignore
            
            except Exception as e:
                print(f"Error getting connected devices: {e}")
            
            return devices
        
        def get_capabilities(self) -> Dict[str, bool]:
            """Get Windows provider capabilities."""
            advanced_usb_monitoring = False
            if HAS_USB_MONITOR and has_admin_privileges is not None:
                try:
                    advanced_usb_monitoring = has_admin_privileges()
                except Exception:
                    pass
            
            return {
                'device_monitoring': True,
                'usb_devices': True,
                'bluetooth_devices': False,  # Limited support
                'display_devices': False,    # Limited support
                'mount_detection': True,
                'advanced_usb_monitoring': advanced_usb_monitoring,
            }

else:
    # Stub classes for non-Windows platforms or missing dependencies
    class WindowsSessionProvider(SessionProvider):  # type: ignore
        def start(self, callback): return False
        def stop(self): pass
        def get_current_sessions(self): return []
        def get_capabilities(self): return {}
    
    class WindowsDeviceProvider(DeviceProvider):  # type: ignore
        def start(self, callback): return False
        def stop(self): pass
        def get_connected_devices(self): return []
        def get_capabilities(self): return {}