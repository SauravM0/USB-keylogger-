"""
Main window UI module.
Modern Tkinter interface with tabs for Dashboard, Sessions, Analytics, and Settings.
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
from typing import Optional, Callable, Any
from datetime import datetime


class MainWindow:
    """Main application window with tabbed interface."""
    
    def __init__(self, 
                 on_start_capture: Optional[Callable] = None,
                 on_pause_capture: Optional[Callable] = None,
                 on_stop_capture: Optional[Callable] = None,
                 on_panic_delete: Optional[Callable] = None):
        """Initialize main window with callbacks."""
        self.root = tk.Tk()
        self.root.title("Keystroke Analyzer - Ethical Recording")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        # Ensure window is visible and brought to front
        self.root.lift()
        self.root.attributes('-topmost', True)
        self.root.after_idle(self.root.attributes, '-topmost', False)
        self.root.focus_force()
        
        # Callbacks
        self.on_start_capture = on_start_capture
        self.on_pause_capture = on_pause_capture
        self.on_stop_capture = on_stop_capture
        self.on_panic_delete = on_panic_delete
        
        # State variables
        self.is_recording = False
        self.is_paused = False
        self.session_start_time: Optional[datetime] = None
        self.keystroke_count = 0
        self.current_app = "None"
        self.app: Any = None  # Reference to the main application
        
        # Create UI components
        self._setup_styles()
        self._create_status_banner()
        self._create_notebook_tabs()
        
        # Start UI update loop
        self._update_ui()
    
    def _setup_styles(self) -> None:
        """Configure ttk styles."""
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Button styles
        self.style.configure('Success.TButton', background='#27ae60', foreground='white', 
                           font=('Segoe UI', 11, 'bold'), padding=10)
        self.style.configure('Danger.TButton', background='#e74c3c', foreground='white',
                           font=('Segoe UI', 11, 'bold'), padding=10)
        self.style.configure('Warning.TButton', background='#f39c12', foreground='white',
                           font=('Segoe UI', 11, 'bold'), padding=10)
        
        # Label styles
        self.style.configure('Title.TLabel', font=('Segoe UI', 16, 'bold'), foreground='#2c3e50')
        self.style.configure('Stat.TLabel', font=('Segoe UI', 24, 'bold'), foreground='#3498db')
    
    def _create_status_banner(self) -> None:
        """Create prominent status banner at top."""
        self.status_frame = tk.Frame(self.root, bg='#f0f0f0', height=50)
        self.status_frame.pack(fill=tk.X, pady=(0, 5))
        self.status_frame.pack_propagate(False)
        
        self.status_label = tk.Label(self.status_frame, text="⚫ STOPPED - Not Recording",
                                     font=('Segoe UI', 14, 'bold'), bg='#f0f0f0', fg='#2c3e50')
        self.status_label.pack(pady=10)
    
    def _create_notebook_tabs(self) -> None:
        """Create main tabbed interface."""
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Create tabs
        from .tabs import (DashboardTab, SessionsTab, AnalyticsTab, SettingsTab, 
                          AboutTab, TimelineTab, DevicesTab, USBActivityTab)
        from .sandbox_tab import SandboxTab  # Import the new Sandbox tab
        
        self.dashboard = DashboardTab(self.notebook, self)
        self.timeline = TimelineTab(self.notebook, self)
        self.devices = DevicesTab(self.notebook, self)
        self.usb_activity = USBActivityTab(self.notebook, self)
        self.sandbox = SandboxTab(self.notebook, self)  # Add the new Sandbox tab
        self.sessions = SessionsTab(self.notebook, self)
        self.analytics = AnalyticsTab(self.notebook, self)
        self.settings = SettingsTab(self.notebook, self)
        self.about = AboutTab(self.notebook, self)
        
        self.notebook.add(self.dashboard.frame, text="  Dashboard  ")
        self.notebook.add(self.timeline.frame, text="  Timeline  ")
        self.notebook.add(self.devices.frame, text="  Devices  ")
        self.notebook.add(self.usb_activity.frame, text="  USB Activity  ")
        self.notebook.add(self.sandbox.frame, text="  Sandbox  ")  # Add to notebook
        self.notebook.add(self.sessions.frame, text="  Sessions  ")
        self.notebook.add(self.analytics.frame, text="  Analytics  ")
        self.notebook.add(self.settings.frame, text="  Settings  ")
        self.notebook.add(self.about.frame, text="  About  ")
    
    def update_status_banner(self) -> None:
        """Update status banner based on recording state."""
        if self.is_recording:
            if self.is_paused:
                self.status_label.config(text="⏸ PAUSED - Recording Paused",
                                        bg='#f39c12', fg='white')
                self.status_frame.config(bg='#f39c12')
            else:
                self.status_label.config(text="🔴 RECORDING - Logging Active",
                                        bg='#e74c3c', fg='white')
                self.status_frame.config(bg='#e74c3c')
        else:
            self.status_label.config(text="⚫ STOPPED - Not Recording",
                                    bg='#f0f0f0', fg='#2c3e50')
            self.status_frame.config(bg='#f0f0f0')
    
    def _update_ui(self) -> None:
        """Update UI elements periodically."""
        # Update dashboard timer and stats
        self.dashboard.update_display()
        
        # Schedule next update
        self.root.after(1000, self._update_ui)
    
    def update_stats(self, keystroke_count: int, current_app: str) -> None:
        """Update statistics from external controller."""
        self.keystroke_count = keystroke_count
        self.current_app = current_app
    
    def run(self) -> None:
        """Start the main event loop."""
        self.root.mainloop()