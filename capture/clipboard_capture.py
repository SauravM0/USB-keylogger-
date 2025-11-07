"""
Clipboard capture module.
Monitors clipboard for text changes (opt-in only).
"""

import threading
import time
from typing import Optional, Callable
from datetime import datetime


class ClipboardCapture:
    """Captures clipboard text changes (disabled by default)."""
    
    def __init__(self, on_clipboard_change: Optional[Callable] = None):
        """
        Initialize clipboard capture.
        
        Args:
            on_clipboard_change: Callback function(content, timestamp)
        """
        self.on_clipboard_change = on_clipboard_change
        self.is_capturing = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._last_content: str = ""
        self.poll_interval = 2.0  # Check every 2 seconds
    
    def _get_clipboard_text(self) -> Optional[str]:
        """
        Get current clipboard text (cross-platform).
        
        Returns:
            Clipboard text or None if unavailable
        """
        try:
            # Try using tkinter (available on all platforms with Python)
            import tkinter as tk
            
            root = tk.Tk()
            root.withdraw()  # Hide window
            
            try:
                text = root.clipboard_get()
                root.destroy()
                return text
            except tk.TclError:
                root.destroy()
                return None
        except Exception:
            return None
    
    def _monitor_loop(self) -> None:
        """Background monitoring loop."""
        while not self._stop_event.is_set():
            try:
                current_content = self._get_clipboard_text()
                
                # Check if content changed and is not empty
                if (current_content and 
                    current_content != self._last_content and
                    len(current_content.strip()) > 0):
                    
                    self._last_content = current_content
                    
                    # Call callback
                    if self.on_clipboard_change:
                        self.on_clipboard_change(
                            current_content,
                            datetime.now()
                        )
            
            except Exception as e:
                print(f"Error in clipboard monitoring: {e}")
            
            # Wait for next poll
            self._stop_event.wait(self.poll_interval)
    
    def start(self) -> bool:
        """
        Start monitoring clipboard.
        
        Returns:
            True if started successfully
        """
        if self.is_capturing:
            return False
        
        try:
            self.is_capturing = True
            self._stop_event.clear()
            
            # Initialize last content
            self._last_content = self._get_clipboard_text() or ""
            
            # Start monitoring thread
            self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
            self._thread.start()
            
            return True
        except Exception as e:
            print(f"Failed to start clipboard capture: {e}")
            self.is_capturing = False
            return False
    
    def stop(self) -> None:
        """Stop monitoring clipboard."""
        if not self.is_capturing:
            return
        
        self.is_capturing = False
        self._stop_event.set()
        
        if self._thread:
            self._thread.join(timeout=5.0)
            self._thread = None
    
    def get_status(self) -> dict:
        """
        Get current capture status.
        
        Returns:
            Dictionary with status information
        """
        return {
            'is_capturing': self.is_capturing,
            'poll_interval': self.poll_interval
        }
