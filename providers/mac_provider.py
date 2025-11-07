"""
macOS-specific provider for session and device monitoring.
Uses Unified Logging, IOKit, and system utilities.
"""

import sys
import threading
import time
import subprocess
from datetime import datetime
from typing import Optional, Callable, Dict, List

from .base import (
    SessionProvider, DeviceProvider, SystemEvent, DeviceEvent,
    EventType, SessionSource, DeviceEventType, DeviceBus
)

# Platform check
if sys.platform != 'darwin':
    # Stub classes for non-macOS
    class MacSessionProvider(SessionProvider):
        def start(self, callback): return False
        def stop(self): pass
        def get_current_sessions(self): return []
        def get_capabilities(self): return {}
    
    class MacDeviceProvider(DeviceProvider):
        def start(self, callback): return False
        def stop(self): pass
        def get_connected_devices(self): return []
        def get_capabilities(self): return {}
else:
    try:
        import psutil
        HAS_PSUTIL = True
    except ImportError:
        HAS_PSUTIL = False
    
    
    class MacSessionProvider(SessionProvider):
        """macOS session monitoring using unified logging and who."""
        
        def __init__(self):
            """Initialize macOS session provider."""
            super().__init__()
            self._monitor_thread: Optional[threading.Thread] = None
            self._stop_event = threading.Event()
            self._last_check_time = datetime.now()
        
        def start(self, callback: Callable[[SystemEvent], None]) -> bool:
            """Start monitoring macOS session events."""
            if self._running:
                return True
            
            self._callback = callback
            self._running = True
            self._stop_event.clear()
            
            # Start monitoring thread
            self._monitor_thread = threading.Thread(target=self._monitor_sessions, daemon=True)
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
        
        def _monitor_sessions(self) -> None:
            """Monitor session changes in background thread."""
            while not self._stop_event.is_set():
                try:
                    self._check_log_events()
                except Exception as e:
                    print(f"Error monitoring macOS sessions: {e}")
                
                # Poll every 3 seconds
                time.sleep(3)
        
        def _check_log_events(self) -> None:
            """Check unified log for session events."""
            try:
                # Use 'log show' to get recent events
                since_time = self._last_check_time.strftime('%Y-%m-%d %H:%M:%S')
                
                cmd = [
                    'log', 'show',
                    '--predicate', 'subsystem == "com.apple.loginwindow"',
                    '--start', since_time,
                    '--style', 'json'
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                
                if result.returncode == 0 and result.stdout:
                    # Parse log entries (simplified)
                    import json
                    try:
                        entries = json.loads(result.stdout)
                        if isinstance(entries, list):
                            for entry in entries:
                                self._process_log_entry(entry)
                    except json.JSONDecodeError:
                        pass
                
                self._last_check_time = datetime.now()
            
            except subprocess.TimeoutExpired:
                pass
            except FileNotFoundError:
                # 'log' command not available
                pass
            except Exception as e:
                print(f"Error checking unified log: {e}")
        
        def _process_log_entry(self, entry: Dict) -> None:
            """Process a unified log entry for session events."""
            try:
                message = entry.get('eventMessage', '')
                
                # Look for session-related messages
                event_type = None
                
                if 'login' in message.lower() or 'authenticated' in message.lower():
                    event_type = EventType.LOGIN
                elif 'logout' in message.lower() or 'session ended' in message.lower():
                    event_type = EventType.LOGOUT
                elif 'locked' in message.lower() or 'screen saver' in message.lower():
                    event_type = EventType.LOCK
                elif 'unlocked' in message.lower():
                    event_type = EventType.UNLOCK
                
                if event_type:
                    # Get current user
                    import getpass
                    user = getpass.getuser()
                    
                    timestamp_str = entry.get('timestamp', '')
                    try:
                        timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                    except Exception:
                        timestamp = datetime.now()
                    
                    sys_event = SystemEvent(
                        timestamp=timestamp,
                        event_type=event_type,
                        user=user,
                        session_source=SessionSource.CONSOLE,
                        raw_metadata={'message': message}
                    )
                    
                    if self._callback:
                        self._callback(sys_event)
            
            except Exception as e:
                print(f"Error processing log entry: {e}")
        
        def get_current_sessions(self) -> List[Dict]:
            """Get currently logged-in users."""
            sessions = []
            
            try:
                if HAS_PSUTIL:
                    users = psutil.users()
                    for user in users:
                        sessions.append({
                            'user': user.name,
                            'host': user.host or 'local',
                            'started': datetime.fromtimestamp(user.started).isoformat(),
                            'terminal': user.terminal or 'console',
                        })
                else:
                    # Fallback to 'who' command
                    result = subprocess.run(['who'], capture_output=True, text=True, timeout=2)
                    if result.returncode == 0:
                        for line in result.stdout.strip().split('\n'):
                            parts = line.split()
                            if parts:
                                sessions.append({
                                    'user': parts[0],
                                    'terminal': parts[1] if len(parts) > 1 else 'console',
                                })
            except Exception as e:
                print(f"Error getting current sessions: {e}")
            
            return sessions
        
        def get_capabilities(self) -> Dict[str, bool]:
            """Get macOS provider capabilities."""
            return {
                'session_monitoring': True,
                'login_logout': True,
                'lock_unlock': True,  # Limited
                'rdp_detection': False,
                'ssh_detection': True,
                'remote_host': False,
            }
    
    
    class MacDeviceProvider(DeviceProvider):
        """macOS device monitoring using system_profiler and IOKit."""
        
        def __init__(self):
            """Initialize macOS device provider."""
            super().__init__()
            self._monitor_thread: Optional[threading.Thread] = None
            self._stop_event = threading.Event()
            self._known_devices = set()
        
        def start(self, callback: Callable[[DeviceEvent], None]) -> bool:
            """Start monitoring macOS device events."""
            if self._running:
                return True
            
            self._callback = callback
            self._running = True
            self._stop_event.clear()
            
            # Get initial device list
            self._scan_devices(is_initial=True)
            
            # Start monitoring thread
            self._monitor_thread = threading.Thread(target=self._monitor_devices, daemon=True)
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
        
        def _monitor_devices(self) -> None:
            """Monitor device changes in background thread."""
            while not self._stop_event.is_set():
                try:
                    self._scan_devices(is_initial=False)
                except Exception as e:
                    print(f"Error monitoring devices: {e}")
                
                # Poll every 3 seconds
                time.sleep(3)
        
        def _scan_devices(self, is_initial: bool = False) -> None:
            """Scan for device changes using system_profiler."""
            try:
                # Run system_profiler to get USB devices
                result = subprocess.run(
                    ['system_profiler', 'SPUSBDataType', '-json'],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                
                if result.returncode != 0:
                    return
                
                import json
                data = json.loads(result.stdout)
                current_devices = set()
                
                # Parse USB device tree
                if 'SPUSBDataType' in data:
                    for controller in data['SPUSBDataType']:
                        self._parse_usb_tree(controller, current_devices, is_initial)
                
                # Detect removed devices
                if not is_initial:
                    removed = self._known_devices - current_devices
                    for device_id in removed:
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
            
            except subprocess.TimeoutExpired:
                pass
            except Exception as e:
                print(f"Error scanning devices: {e}")
        
        def _parse_usb_tree(self, node: Dict, current_devices: set, is_initial: bool) -> None:
            """Recursively parse USB device tree."""
            try:
                if '_name' in node:
                    device_name = node['_name']
                    vendor_id = node.get('vendor_id', '').replace('0x', '')
                    product_id = node.get('product_id', '').replace('0x', '')
                    serial = node.get('serial_num', '')
                    
                    device_id = f"{device_name}_{vendor_id}_{product_id}_{serial}"
                    current_devices.add(device_id)
                    
                    # Check if new device
                    if not is_initial and device_id not in self._known_devices:
                        event = DeviceEvent(
                            timestamp=datetime.now(),
                            event_type=DeviceEventType.ATTACH,
                            bus=DeviceBus.USB,
                            vendor_id=vendor_id or None,
                            product_id=product_id or None,
                            serial=serial or None,
                            device_name=device_name,
                            raw_metadata={'location_id': node.get('location_id')}
                        )
                        if self._callback:
                            self._callback(event)
                
                # Recursively process children
                if '_items' in node:
                    for child in node['_items']:
                        self._parse_usb_tree(child, current_devices, is_initial)
            
            except Exception as e:
                print(f"Error parsing USB tree node: {e}")
        
        def get_connected_devices(self) -> List[Dict]:
            """Get currently connected USB devices."""
            devices = []
            
            try:
                result = subprocess.run(
                    ['system_profiler', 'SPUSBDataType', '-json'],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                
                if result.returncode == 0:
                    import json
                    data = json.loads(result.stdout)
                    
                    if 'SPUSBDataType' in data:
                        for controller in data['SPUSBDataType']:
                            self._collect_usb_devices(controller, devices)
            
            except Exception as e:
                print(f"Error getting connected devices: {e}")
            
            return devices
        
        def _collect_usb_devices(self, node: Dict, devices: List[Dict]) -> None:
            """Recursively collect USB devices."""
            try:
                if '_name' in node:
                    devices.append({
                        'bus': 'usb',
                        'name': node['_name'],
                        'vendor_id': node.get('vendor_id', '').replace('0x', ''),
                        'product_id': node.get('product_id', '').replace('0x', ''),
                        'serial': node.get('serial_num'),
                    })
                
                if '_items' in node:
                    for child in node['_items']:
                        self._collect_usb_devices(child, devices)
            
            except Exception:
                pass
        
        def get_capabilities(self) -> Dict[str, bool]:
            """Get macOS provider capabilities."""
            return {
                'device_monitoring': True,
                'usb_devices': True,
                'bluetooth_devices': False,  # Can be added via IOBluetooth
                'display_devices': False,    # Can be added via Quartz
                'mount_detection': True,     # Can monitor via DiskArbitration
            }
