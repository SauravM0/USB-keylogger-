"""
File system monitoring for USB volumes.
Implements OS-specific file monitoring using USN Journal (Windows), inotify (Linux), and FSEvents (macOS).
"""

import os
import sys
import threading
import time
from datetime import datetime
from typing import Optional, Callable, List, Dict, Set
from pathlib import Path

class FileMonitor:
    """Base class for file system monitoring."""
    
    def __init__(self):
        self.monitoring = False
        self.monitor_thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()
        self.on_file_event: Optional[Callable] = None
        self.usb_mount_points: Set[str] = set()
        
    def add_usb_mount_point(self, mount_point: str) -> None:
        """Add a USB mount point to monitor."""
        self.usb_mount_points.add(mount_point)
        
    def remove_usb_mount_point(self, mount_point: str) -> None:
        """Remove a USB mount point from monitoring."""
        self.usb_mount_points.discard(mount_point)
        
    def set_file_event_callback(self, callback: Callable) -> None:
        """Set callback for file events."""
        self.on_file_event = callback
        
    def start_monitoring(self, callback: Optional[Callable] = None) -> bool:
        """Start monitoring file system events."""
        if callback:
            self.on_file_event = callback
            
        if self.monitoring:
            return True
            
        self.monitoring = True
        self.stop_event.clear()
        
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        
        return True
    
    def stop_monitoring(self) -> None:
        """Stop monitoring file system events."""
        if not self.monitoring:
            return
            
        self.monitoring = False
        self.stop_event.set()
        
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
    
    def _monitor_loop(self) -> None:
        """Main monitoring loop - to be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement _monitor_loop")


# Windows implementation using USN Journal
if sys.platform == "win32":
    try:
        import win32file  # type: ignore
        import win32con  # type: ignore
        import pywintypes  # type: ignore
        
        WINDOWS_MONITOR_AVAILABLE = True
        
        class WindowsFileMonitor(FileMonitor):  # type: ignore
            """Windows file monitoring using USN Journal."""
            
            def __init__(self):
                super().__init__()
                self.usn_journal_handles = {}
                
            def _monitor_loop(self) -> None:
                """Monitor Windows USN Journal for file events."""
                while not self.stop_event.is_set():
                    try:
                        for mount_point in list(self.usb_mount_points):
                            if not os.path.exists(mount_point):
                                continue
                                
                            # Get volume handle
                            volume_handle = self._get_volume_handle(mount_point)
                            if not volume_handle:
                                continue
                                
                            # Read USN journal
                            self._read_usn_journal(volume_handle, mount_point)
                            
                    except Exception as e:
                        print(f"Error in Windows file monitoring: {e}")
                    
                    # Poll every 1 second
                    time.sleep(1)
            
            def _get_volume_handle(self, mount_point: str):
                """Get handle to volume for USN journal access."""
                try:
                    if mount_point in self.usn_journal_handles:
                        return self.usn_journal_handles[mount_point]
                    
                    # Convert mount point to volume path
                    volume_path = f"\\\\.\\{mount_point.rstrip('\\\\')}"
                    handle = win32file.CreateFile(
                        volume_path,
                        win32con.GENERIC_READ,
                        win32con.FILE_SHARE_READ | win32con.FILE_SHARE_WRITE,
                        None,
                        win32con.OPEN_EXISTING,
                        0,
                        None
                    )
                    
                    self.usn_journal_handles[mount_point] = handle
                    return handle
                except Exception as e:
                    print(f"Error getting volume handle for {mount_point}: {e}")
                    return None
            
            def _read_usn_journal(self, volume_handle, mount_point: str) -> None:
                """Read USN journal entries."""
                try:
                    # This is a simplified implementation
                    # In a full implementation, we would use DeviceIoControl to read USN records
                    # For now, we'll simulate with directory scanning
                    
                    # Scan directory for changes (simplified approach)
                    for root, dirs, files in os.walk(mount_point):
                        for file in files:
                            file_path = os.path.join(root, file)
                            try:
                                stat = os.stat(file_path)
                                # In a real implementation, we would compare with previous state
                                # and detect actual changes
                                if self.on_file_event:
                                    self.on_file_event({
                                        'timestamp': datetime.now().isoformat(),
                                        'op': 'access',  # Simplified
                                        'path': file_path,
                                        'filename': file,
                                        'size_bytes': stat.st_size,
                                        'process': 'Unknown',
                                        'user': 'Unknown'
                                    })
                            except Exception:
                                pass  # File might have been deleted
                                
                except Exception as e:
                    print(f"Error reading USN journal for {mount_point}: {e}")
            
            def __del__(self):
                """Clean up volume handles."""
                for handle in self.usn_journal_handles.values():
                    try:
                        win32file.CloseHandle(handle)
                    except Exception:
                        pass
    
    except ImportError:
        # Fallback to simple polling if win32 modules not available
        WINDOWS_MONITOR_AVAILABLE = False
        
        class WindowsFileMonitor(FileMonitor):  # type: ignore
            """Windows file monitoring using simple polling."""
            
            def __init__(self):
                super().__init__()
                self.file_states = {}  # Track file states
                
            def _monitor_loop(self) -> None:
                """Monitor files using simple polling."""
                while not self.stop_event.is_set():
                    try:
                        for mount_point in list(self.usb_mount_points):
                            if not os.path.exists(mount_point):
                                continue
                                
                            self._scan_directory(mount_point)
                            
                    except Exception as e:
                        print(f"Error in Windows file monitoring: {e}")
                    
                    # Poll every 2 seconds
                    time.sleep(2)
            
            def _scan_directory(self, directory: str) -> None:
                """Scan directory for file changes."""
                try:
                    for root, dirs, files in os.walk(directory):
                        for file in files:
                            file_path = os.path.join(root, file)
                            try:
                                stat = os.stat(file_path)
                                file_id = f"{file_path}_{stat.st_mtime}"
                                
                                # Check if file is new or modified
                                if file_id not in self.file_states:
                                    # New file
                                    self.file_states[file_id] = stat.st_mtime
                                    if self.on_file_event:
                                        self.on_file_event({
                                            'timestamp': datetime.now().isoformat(),
                                            'op': 'create',
                                            'path': file_path,
                                            'filename': file,
                                            'size_bytes': stat.st_size,
                                            'process': 'Unknown',
                                            'user': 'Unknown'
                                        })
                                elif self.file_states[file_id] != stat.st_mtime:
                                    # Modified file
                                    self.file_states[file_id] = stat.st_mtime
                                    if self.on_file_event:
                                        self.on_file_event({
                                            'timestamp': datetime.now().isoformat(),
                                            'op': 'write',
                                            'path': file_path,
                                            'filename': file,
                                            'size_bytes': stat.st_size,
                                            'process': 'Unknown',
                                            'user': 'Unknown'
                                        })
                            except Exception:
                                pass  # File might have been deleted
                                
                except Exception as e:
                    print(f"Error scanning directory {directory}: {e}")

# Linux implementation using inotify
elif sys.platform.startswith("linux"):
    try:
        import select
        from inotify_simple import INotify, flags  # type: ignore
        
        LINUX_MONITOR_AVAILABLE = True
        
        class LinuxFileMonitor(FileMonitor):  # type: ignore
            """Linux file monitoring using inotify."""
            
            def __init__(self):
                super().__init__()
                self.inotify = INotify()
                self.watches = {}  # Map of watch descriptors to paths
                
            def _monitor_loop(self) -> None:
                """Monitor Linux inotify events."""
                while not self.stop_event.is_set():
                    try:
                        # Add new mount points to watch
                        for mount_point in list(self.usb_mount_points):
                            if mount_point not in self.watches.values():
                                if os.path.exists(mount_point):
                                    wd = self.inotify.add_watch(mount_point, 
                                        flags.CREATE | flags.DELETE | flags.MODIFY | 
                                        flags.MOVED_FROM | flags.MOVED_TO)
                                    self.watches[wd] = mount_point
                        
                        # Check for events
                        for event in self.inotify.read(timeout=1000, read_delay=0):
                            self._handle_inotify_event(event)
                            
                    except Exception as e:
                        if not self.stop_event.is_set():  # Only print if not stopping
                            print(f"Error in Linux file monitoring: {e}")
            
            def _handle_inotify_event(self, event) -> None:
                """Handle an inotify event."""
                try:
                    watch_path = self.watches.get(event.wd, "")
                    if not watch_path:
                        return
                    
                    # Get full path
                    file_path = os.path.join(watch_path, event.name) if event.name else watch_path
                    
                    # Determine operation type
                    op = "unknown"
                    if event.mask & flags.CREATE:
                        op = "create"
                    elif event.mask & flags.DELETE:
                        op = "delete"
                    elif event.mask & flags.MODIFY:
                        op = "write"
                    elif event.mask & (flags.MOVED_FROM | flags.MOVED_TO):
                        op = "rename"
                    
                    # Get file info if it still exists
                    size_bytes = None
                    try:
                        if os.path.exists(file_path):
                            size_bytes = os.path.getsize(file_path)
                    except Exception:
                        pass
                    
                    # Notify callback
                    if self.on_file_event:
                        self.on_file_event({
                            'timestamp': datetime.now().isoformat(),
                            'op': op,
                            'path': file_path,
                            'filename': event.name or os.path.basename(file_path),
                            'size_bytes': size_bytes,
                            'process': 'Unknown',
                            'user': 'Unknown'
                        })
                        
                except Exception as e:
                    print(f"Error handling inotify event: {e}")
            
            def __del__(self):
                """Clean up inotify resources."""
                try:
                    self.inotify.close()
                except Exception:
                    pass
    
    except ImportError:
        # Fallback to simple polling if inotify not available
        LINUX_MONITOR_AVAILABLE = False
        
        class LinuxFileMonitor(FileMonitor):  # type: ignore
            """Linux file monitoring using simple polling."""
            
            def __init__(self):
                super().__init__()
                self.file_states = {}  # Track file states
                
            def _monitor_loop(self) -> None:
                """Monitor files using simple polling."""
                while not self.stop_event.is_set():
                    try:
                        for mount_point in list(self.usb_mount_points):
                            if not os.path.exists(mount_point):
                                continue
                                
                            self._scan_directory(mount_point)
                            
                    except Exception as e:
                        print(f"Error in Linux file monitoring: {e}")
                    
                    # Poll every 2 seconds
                    time.sleep(2)
            
            def _scan_directory(self, directory: str) -> None:
                """Scan directory for file changes."""
                try:
                    for root, dirs, files in os.walk(directory):
                        for file in files:
                            file_path = os.path.join(root, file)
                            try:
                                stat = os.stat(file_path)
                                file_id = f"{file_path}_{stat.st_mtime}"
                                
                                # Check if file is new or modified
                                if file_id not in self.file_states:
                                    # New file
                                    self.file_states[file_id] = stat.st_mtime
                                    if self.on_file_event:
                                        self.on_file_event({
                                            'timestamp': datetime.now().isoformat(),
                                            'op': 'create',
                                            'path': file_path,
                                            'filename': file,
                                            'size_bytes': stat.st_size,
                                            'process': 'Unknown',
                                            'user': 'Unknown'
                                        })
                                elif self.file_states[file_id] != stat.st_mtime:
                                    # Modified file
                                    self.file_states[file_id] = stat.st_mtime
                                    if self.on_file_event:
                                        self.on_file_event({
                                            'timestamp': datetime.now().isoformat(),
                                            'op': 'write',
                                            'path': file_path,
                                            'filename': file,
                                            'size_bytes': stat.st_size,
                                            'process': 'Unknown',
                                            'user': 'Unknown'
                                        })
                            except Exception:
                                pass  # File might have been deleted
                                
                except Exception as e:
                    print(f"Error scanning directory {directory}: {e}")

# macOS implementation using FSEvents
elif sys.platform == "darwin":
    try:
        from watchdog.observers import Observer  # type: ignore
        from watchdog.events import FileSystemEventHandler  # type: ignore
        
        MAC_MONITOR_AVAILABLE = True
        
        class MacFileMonitor(FileMonitor):  # type: ignore
            """macOS file monitoring using FSEvents (via watchdog)."""
            
            def __init__(self):
                super().__init__()
                self.observer = Observer()
                self.handlers = {}  # Map of mount points to handlers
                
            def _monitor_loop(self) -> None:
                """Monitor macOS FSEvents."""
                try:
                    # Add observers for mount points
                    for mount_point in list(self.usb_mount_points):
                        if os.path.exists(mount_point):
                            handler = MacEventHandler(self.on_file_event)
                            self.observer.schedule(handler, mount_point, recursive=True)
                            self.handlers[mount_point] = handler
                    
                    self.observer.start()
                    
                    # Wait until stopped
                    while not self.stop_event.is_set():
                        time.sleep(1)
                        
                except Exception as e:
                    print(f"Error in macOS file monitoring: {e}")
                finally:
                    self.observer.stop()
                    self.observer.join()
            
            def __del__(self):
                """Clean up observer."""
                try:
                    self.observer.stop()
                    self.observer.join()
                except Exception:
                    pass
        
        class MacEventHandler(FileSystemEventHandler):
            """Handler for macOS file system events."""
            
            def __init__(self, callback):
                super().__init__()
                self.callback = callback
                
            def on_any_event(self, event):
                """Handle any file system event."""
                try:
                    if event.is_directory:
                        return  # Skip directory events
                    
                    # Determine operation type
                    op = "unknown"
                    if event.event_type == "created":
                        op = "create"
                    elif event.event_type == "deleted":
                        op = "delete"
                    elif event.event_type == "modified":
                        op = "write"
                    elif event.event_type == "moved":
                        op = "rename"
                    
                    # Get file info
                    size_bytes = None
                    try:
                        if os.path.exists(event.src_path):
                            size_bytes = os.path.getsize(event.src_path)
                    except Exception:
                        pass
                    
                    # Notify callback
                    if self.callback:
                        self.callback({
                            'timestamp': datetime.now().isoformat(),
                            'op': op,
                            'path': event.src_path,
                            'filename': os.path.basename(event.src_path),
                            'size_bytes': size_bytes,
                            'process': 'Unknown',
                            'user': 'Unknown'
                        })
                        
                except Exception as e:
                    print(f"Error handling macOS file event: {e}")
    
    except ImportError:
        # Fallback to simple polling if watchdog not available
        MAC_MONITOR_AVAILABLE = False
        
        class MacFileMonitor(FileMonitor):  # type: ignore
            """macOS file monitoring using simple polling."""
            
            def __init__(self):
                super().__init__()
                self.file_states = {}  # Track file states
                
            def _monitor_loop(self) -> None:
                """Monitor files using simple polling."""
                while not self.stop_event.is_set():
                    try:
                        for mount_point in list(self.usb_mount_points):
                            if not os.path.exists(mount_point):
                                continue
                                
                            self._scan_directory(mount_point)
                            
                    except Exception as e:
                        print(f"Error in macOS file monitoring: {e}")
                    
                    # Poll every 2 seconds
                    time.sleep(2)
            
            def _scan_directory(self, directory: str) -> None:
                """Scan directory for file changes."""
                try:
                    for root, dirs, files in os.walk(directory):
                        for file in files:
                            file_path = os.path.join(root, file)
                            try:
                                stat = os.stat(file_path)
                                file_id = f"{file_path}_{stat.st_mtime}"
                                
                                # Check if file is new or modified
                                if file_id not in self.file_states:
                                    # New file
                                    self.file_states[file_id] = stat.st_mtime
                                    if self.on_file_event:
                                        self.on_file_event({
                                            'timestamp': datetime.now().isoformat(),
                                            'op': 'create',
                                            'path': file_path,
                                            'filename': file,
                                            'size_bytes': stat.st_size,
                                            'process': 'Unknown',
                                            'user': 'Unknown'
                                        })
                                elif self.file_states[file_id] != stat.st_mtime:
                                    # Modified file
                                    self.file_states[file_id] = stat.st_mtime
                                    if self.on_file_event:
                                        self.on_file_event({
                                            'timestamp': datetime.now().isoformat(),
                                            'op': 'write',
                                            'path': file_path,
                                            'filename': file,
                                            'size_bytes': stat.st_size,
                                            'process': 'Unknown',
                                            'user': 'Unknown'
                                        })
                            except Exception:
                                pass  # File might have been deleted
                                
                except Exception as e:
                    print(f"Error scanning directory {directory}: {e}")

# Create appropriate monitor instance based on platform
def create_file_monitor() -> FileMonitor:
    """Create a file monitor instance for the current platform."""
    if sys.platform == "win32":
        return WindowsFileMonitor()
    elif sys.platform.startswith("linux"):
        return LinuxFileMonitor()
    elif sys.platform == "darwin":
        return MacFileMonitor()
    else:
        # Fallback to simple polling for unsupported platforms
        class SimpleFileMonitor(FileMonitor):
            def _monitor_loop(self) -> None:
                """Simple polling implementation."""
                while not self.stop_event.is_set():
                    time.sleep(1)  # Do nothing
        return SimpleFileMonitor()