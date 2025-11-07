"""
Linux-specific provider for session and device monitoring.
Uses systemd-journal, udev, and system utilities.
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
if sys.platform != 'linux':
    # Stub classes for non-Linux
    class LinuxSessionProvider(SessionProvider):
        def start(self, callback): return False
        def stop(self): pass
        def get_current_sessions(self): return []
        def get_capabilities(self): return {}
    
    class LinuxDeviceProvider(DeviceProvider):
        def start(self, callback): return False
        def stop(self): pass
        def get_connected_devices(self): return []
        def get_capabilities(self): return {}
else:
    try:
        import pyudev
        HAS_PYUDEV = True
    except ImportError:
        HAS_PYUDEV = False
    
    try:
        import psutil
        HAS_PSUTIL = True
    except ImportError:
        HAS_PSUTIL = False
    
    
    class LinuxSessionProvider(SessionProvider):
        """Linux session monitoring using journalctl and who."""
        
        def __init__(self):
            """Initialize Linux session provider."""
            super().__init__()
            self._monitor_thread: Optional[threading.Thread] = None
            self._stop_event = threading.Event()
            self._last_check_time = datetime.now()
        
        def start(self, callback: Callable[[SystemEvent], None]) -> bool:
            """Start monitoring Linux session events."""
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
                    self._check_journal_events()
                except Exception as e:
                    print(f"Error monitoring Linux sessions: {e}")
                
                # Poll every 3 seconds
                time.sleep(3)
        
        def _check_journal_events(self) -> None:
            """Check systemd journal for session events."""
            try:
                # Use journalctl to get recent session events
                cmd = [
                    'journalctl',
                    '--since', self._last_check_time.strftime('%Y-%m-%d %H:%M:%S'),
                    '--unit=systemd-logind.service',
                    '--output=json',
                    '--no-pager'
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
                
                if result.returncode == 0 and result.stdout:
                    # Parse journal entries
                    import json
                    for line in result.stdout.strip().split('\n'):
                        if line:
                            try:
                                entry = json.loads(line)
                                self._process_journal_entry(entry)
                            except json.JSONDecodeError:
                                pass
                
                self._last_check_time = datetime.now()
            
            except subprocess.TimeoutExpired:
                pass
            except FileNotFoundError:
                # journalctl not available, use fallback
                pass
            except Exception as e:
                print(f"Error checking journal: {e}")
        
        def _process_journal_entry(self, entry: Dict) -> None:
            """Process a journal entry for session events."""
            try:
                message = entry.get('MESSAGE', '')
                
                # Look for session-related messages
                event_type = None
                user = 'Unknown'
                
                if 'New session' in message or 'Session' in message and 'created' in message:
                    event_type = EventType.LOGIN
                elif 'Removed session' in message or 'Session' in message and 'logged out' in message:
                    event_type = EventType.LOGOUT
                elif 'locked' in message.lower():
                    event_type = EventType.LOCK
                elif 'unlocked' in message.lower():
                    event_type = EventType.UNLOCK
                
                if event_type:
                    # Try to extract username
                    import re
                    user_match = re.search(r'for user (\w+)', message)
                    if user_match:
                        user = user_match.group(1)
                    
                    # Create event
                    timestamp_str = entry.get('__REALTIME_TIMESTAMP', str(int(time.time() * 1000000)))
                    timestamp = datetime.fromtimestamp(int(timestamp_str) / 1000000)
                    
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
                print(f"Error processing journal entry: {e}")
        
        def get_current_sessions(self) -> List[Dict]:
            """Get currently logged-in users using 'who' or psutil."""
            sessions = []
            
            try:
                if HAS_PSUTIL:
                    users = psutil.users()
                    for user in users:
                        sessions.append({
                            'user': user.name,
                            'host': user.host or 'local',
                            'started': datetime.fromtimestamp(user.started).isoformat(),
                            'terminal': user.terminal or 'tty',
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
                                    'terminal': parts[1] if len(parts) > 1 else 'tty',
                                    'host': parts[-1] if len(parts) > 2 else 'local',
                                })
            except Exception as e:
                print(f"Error getting current sessions: {e}")
            
            return sessions
        
        def get_capabilities(self) -> Dict[str, bool]:
            """Get Linux provider capabilities."""
            return {
                'session_monitoring': True,
                'login_logout': True,
                'lock_unlock': True,  # Limited
                'rdp_detection': False,
                'ssh_detection': True,  # Can detect via terminal
                'remote_host': True,
            }
    
    
    class LinuxDeviceProvider(DeviceProvider):
        """Linux device monitoring using udev."""
        
        def __init__(self):
            """Initialize Linux device provider."""
            super().__init__()
            self._monitor_thread: Optional[threading.Thread] = None
            self._stop_event = threading.Event()
            self._context = None
            self._monitor = None
        
        def start(self, callback: Callable[[DeviceEvent], None]) -> bool:
            """Start monitoring Linux device events."""
            if not HAS_PYUDEV:
                print("WARNING: pyudev not available. Device monitoring disabled.")
                return False
            
            if self._running:
                return True
            
            try:
                self._context = pyudev.Context()
                self._monitor = pyudev.Monitor.from_netlink(self._context)
                self._monitor.filter_by(subsystem='usb')
            except Exception as e:
                print(f"ERROR: Failed to initialize udev monitor: {e}")
                return False
            
            self._callback = callback
            self._running = True
            self._stop_event.clear()
            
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
            """Monitor udev events in background thread."""
            try:
                self._monitor.start()
                
                for device in iter(self._monitor.poll, None):
                    if self._stop_event.is_set():
                        break
                    
                    try:
                        self._process_device_event(device)
                    except Exception as e:
                        print(f"Error processing device event: {e}")
            
            except Exception as e:
                print(f"Error in device monitor: {e}")
        
        def _process_device_event(self, device) -> None:
            """Process a udev device event."""
            try:
                action = device.action
                
                if action == 'add':
                    event_type = DeviceEventType.ATTACH
                elif action == 'remove':
                    event_type = DeviceEventType.DETACH
                else:
                    return
                
                # Extract device information
                vendor_id = device.get('ID_VENDOR_ID')
                product_id = device.get('ID_MODEL_ID')
                serial = device.get('ID_SERIAL_SHORT')
                name = device.get('ID_MODEL', 'Unknown Device')
                
                event = DeviceEvent(
                    timestamp=datetime.now(),
                    event_type=event_type,
                    bus=DeviceBus.USB,
                    vendor_id=vendor_id,
                    product_id=product_id,
                    serial=serial,
                    device_name=name,
                    raw_metadata={
                        'subsystem': device.subsystem,
                        'device_path': device.device_path,
                    }
                )
                
                if self._callback:
                    self._callback(event)
            
            except Exception as e:
                print(f"Error processing device: {e}")
        
        def get_connected_devices(self) -> List[Dict]:
            """Get currently connected USB devices."""
            devices = []
            
            try:
                if not HAS_PYUDEV:
                    return devices
                
                context = pyudev.Context()
                for device in context.list_devices(subsystem='usb'):
                    if device.device_type == 'usb_device':
                        devices.append({
                            'bus': 'usb',
                            'name': device.get('ID_MODEL', 'Unknown'),
                            'vendor_id': device.get('ID_VENDOR_ID'),
                            'product_id': device.get('ID_MODEL_ID'),
                            'serial': device.get('ID_SERIAL_SHORT'),
                        })
            
            except Exception as e:
                print(f"Error getting connected devices: {e}")
            
            return devices
        
        def get_capabilities(self) -> Dict[str, bool]:
            """Get Linux provider capabilities."""
            return {
                'device_monitoring': HAS_PYUDEV,
                'usb_devices': HAS_PYUDEV,
                'bluetooth_devices': False,  # Can be added via bluetoothctl
                'display_devices': False,    # Can be added via xrandr
                'mount_detection': True,     # Can monitor /proc/mounts
            }
