"""
Keystroke capture module.
Uses pynput for cross-platform keystroke logging with redaction support.
"""

import sys
import threading
from typing import Optional, Callable, Set
from datetime import datetime
from pynput import keyboard
from pynput.keyboard import Key, KeyCode


class KeystrokeCapture:
    """Captures keystrokes with redaction and ethical safeguards."""
    
    # Password-related window title keywords for redaction
    PASSWORD_KEYWORDS = {
        'password', 'passwd', 'login', 'sign in', 'authenticate', 'authentication',
        'credentials', 'credential', 'secure', 'pin', 'passphrase', 'sudo', 'entry'
    }
    
    def __init__(self, on_keystroke: Optional[Callable] = None):
        """
        Initialize keystroke capture.
        
        Args:
            on_keystroke: Callback function(key, timestamp, app_name, window_title)
        """
        self.on_keystroke = on_keystroke
        self.is_capturing = False
        self.is_paused = False
        self.listener: Optional[keyboard.Listener] = None
        self.excluded_apps: Set[str] = set()
        self.current_app: str = ""
        self.current_window: str = ""
        self._last_key_time: Optional[datetime] = None
        
    def _is_password_field(self) -> bool:
        """
        Check if current window appears to be a password field.
        
        Returns:
            True if likely a password field
        """
        window_lower = self.current_window.lower()
        return any(keyword in window_lower for keyword in self.PASSWORD_KEYWORDS)
    
    def _should_redact(self) -> bool:
        """
        Determine if current keystroke should be redacted.
        
        Returns:
            True if keystroke should be redacted
        """
        # Redact if in password field
        if self._is_password_field():
            return True
        
        # Redact if app is excluded
        if self.current_app in self.excluded_apps:
            return True
        
        return False
    
    def _get_active_window_info(self) -> tuple:
        """
        Get active window information (cross-platform).
        
        Returns:
            Tuple of (app_name, window_title)
        """
        try:
            if sys.platform == 'win32':
                return self._get_windows_active_window()
            elif sys.platform == 'darwin':
                return self._get_macos_active_window()
            else:
                return self._get_linux_active_window()
        except Exception:
            return "Unknown", "Unknown"
    
    def _get_windows_active_window(self) -> tuple:
        """Get active window on Windows."""
        try:
            import ctypes
            from ctypes import wintypes
            
            user32 = ctypes.windll.user32
            
            # Get foreground window handle
            hwnd = user32.GetForegroundWindow()
            
            # Get window title
            length = user32.GetWindowTextLengthW(hwnd)
            buff = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buff, length + 1)
            window_title = buff.value
            
            # Get process ID
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            
            # Get process name
            try:
                import psutil
                process = psutil.Process(pid.value)
                app_name = process.name()
            except (ImportError, Exception):
                app_name = "Unknown"
            
            return app_name, window_title
        except Exception:
            return "Unknown", "Unknown"
    
    def _get_macos_active_window(self) -> tuple:
        """Get active window on macOS."""
        try:
            from AppKit import NSWorkspace
            active_app = NSWorkspace.sharedWorkspace().activeApplication()
            app_name = active_app['NSApplicationName']
            # Note: Getting window title on macOS requires accessibility permissions
            return app_name, app_name
        except Exception:
            return "Unknown", "Unknown"
    
    def _get_linux_active_window(self) -> tuple:
        """Get active window on Linux (X11)."""
        try:
            import subprocess
            
            # Get active window ID
            window_id = subprocess.check_output(
                ['xdotool', 'getactivewindow']
            ).decode().strip()
            
            # Get window name
            window_name = subprocess.check_output(
                ['xdotool', 'getwindowname', window_id]
            ).decode().strip()
            
            # Get window class (app name)
            window_class = subprocess.check_output(
                ['xdotool', 'getwindowclassname', window_id]
            ).decode().strip()
            
            return window_class, window_name
        except Exception:
            return "Unknown", "Unknown"
    
    def _format_key(self, key) -> str:
        """
        Format key for storage.
        
        Args:
            key: Key object from pynput
            
        Returns:
            String representation of key
        """
        try:
            # Handle special keys
            if isinstance(key, Key):
                return f"<{key.name}>"
            # Handle character keys
            elif isinstance(key, KeyCode):
                if key.char:
                    return key.char
                else:
                    return f"<{key.vk}>"
            else:
                return str(key)
        except AttributeError:
            return "<unknown>"
    
    def _on_press(self, key) -> None:
        """
        Internal key press handler.
        
        Args:
            key: Key that was pressed
        """
        if not self.is_capturing or self.is_paused:
            return
        
        try:
            # Update active window info (skip if listener not started - test mode)
            # In test mode, listener is None and current_app/current_window are set manually
            if self.listener is not None:
                self.current_app, self.current_window = self._get_active_window_info()
            
            # Check if should redact
            if self._should_redact():
                # Log redacted keystroke
                formatted_key = "<REDACTED>"
            else:
                # Format key normally
                formatted_key = self._format_key(key)
            
            # Calculate inter-key interval
            current_time = datetime.now()
            if self._last_key_time:
                interval = (current_time - self._last_key_time).total_seconds()
            else:
                interval = 0.0
            self._last_key_time = current_time
            
            # Call callback
            if self.on_keystroke:
                self.on_keystroke(
                    formatted_key,
                    current_time,
                    self.current_app,
                    self.current_window
                )
        
        except Exception as e:
            print(f"Error in keystroke handler: {e}")
    
    def start(self) -> bool:
        """
        Start capturing keystrokes.
        
        Returns:
            True if started successfully
        """
        if self.is_capturing:
            return False
        
        try:
            self.is_capturing = True
            self.is_paused = False
            self._last_key_time = None
            
            # Start listener in non-blocking mode
            self.listener = keyboard.Listener(on_press=self._on_press)
            self.listener.start()
            
            return True
        except Exception as e:
            print(f"Failed to start keystroke capture: {e}")
            self.is_capturing = False
            return False
    
    def pause(self) -> None:
        """Pause keystroke capture (listener stays active)."""
        self.is_paused = True
    
    def resume(self) -> None:
        """Resume keystroke capture."""
        self.is_paused = False
        self._last_key_time = None  # Reset timing
    
    def stop(self) -> None:
        """Stop capturing keystrokes."""
        self.is_capturing = False
        self.is_paused = False
        
        if self.listener:
            self.listener.stop()
            self.listener = None
    
    def add_excluded_app(self, app_name: str) -> None:
        """
        Add app to exclusion list.
        
        Args:
            app_name: Name of app to exclude
        """
        self.excluded_apps.add(app_name)
    
    def remove_excluded_app(self, app_name: str) -> None:
        """
        Remove app from exclusion list.
        
        Args:
            app_name: Name of app to remove from exclusions
        """
        self.excluded_apps.discard(app_name)
    
    def get_status(self) -> dict:
        """
        Get current capture status.
        
        Returns:
            Dictionary with status information
        """
        return {
            'is_capturing': self.is_capturing,
            'is_paused': self.is_paused,
            'current_app': self.current_app,
            'current_window': self.current_window,
            'excluded_apps': list(self.excluded_apps)
        }
