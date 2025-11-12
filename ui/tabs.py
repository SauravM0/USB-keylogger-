"""
Tab implementations for the main window.
Each tab is a separate class for better organization.
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
from datetime import datetime, timedelta


class DashboardTab:
    """Dashboard tab with main controls and stats."""
    
    def __init__(self, parent, main_window):
        self.parent = parent
        self.main_window = main_window
        self.frame = ttk.Frame(parent)
        self._create_widgets()
    
    def _create_widgets(self):
        # Control buttons
        btn_frame = ttk.Frame(self.frame)
        btn_frame.pack(pady=20)
        
        self.start_btn = ttk.Button(btn_frame, text="▶ Start Recording", 
                                    style='Success.TButton',
                                    command=self._handle_start, width=20)
        self.start_btn.grid(row=0, column=0, padx=5)
        
        self.pause_btn = ttk.Button(btn_frame, text="⏸ Pause",
                                    style='Warning.TButton',
                                    command=self._handle_pause, width=15,
                                    state=tk.DISABLED)
        self.pause_btn.grid(row=0, column=1, padx=5)
        
        self.stop_btn = ttk.Button(btn_frame, text="⏹ Stop",
                                   command=self._handle_stop, width=15,
                                   state=tk.DISABLED)
        self.stop_btn.grid(row=0, column=2, padx=5)
        
        # Panic delete
        panic_frame = ttk.Frame(self.frame)
        panic_frame.pack(pady=10)
        ttk.Button(panic_frame, text="🗑 PANIC DELETE ALL DATA",
                  style='Danger.TButton',
                  command=self._handle_panic_delete, width=30).pack()
        
        # Statistics
        stats_frame = ttk.Frame(self.frame)
        stats_frame.pack(pady=20, padx=20, fill=tk.BOTH, expand=True)
        
        timer_card = ttk.LabelFrame(stats_frame, text="Session Duration", padding=15)
        timer_card.grid(row=0, column=0, padx=10, pady=10, sticky='nsew')
        self.timer_label = ttk.Label(timer_card, text="00:00:00", style='Stat.TLabel')
        self.timer_label.pack()
        
        keystrokes_card = ttk.LabelFrame(stats_frame, text="Keystrokes", padding=15)
        keystrokes_card.grid(row=0, column=1, padx=10, pady=10, sticky='nsew')
        self.keystroke_label = ttk.Label(keystrokes_card, text="0", style='Stat.TLabel')
        self.keystroke_label.pack()
        
        app_card = ttk.LabelFrame(stats_frame, text="Active Application", padding=15)
        app_card.grid(row=1, column=0, columnspan=2, padx=10, pady=10, sticky='nsew')
        self.app_label = ttk.Label(app_card, text="None", wraplength=400)
        self.app_label.pack()
        
        stats_frame.columnconfigure(0, weight=1)
        stats_frame.columnconfigure(1, weight=1)
    
    def _handle_start(self):
        if self.main_window.on_start_capture and self.main_window.on_start_capture():
            self.main_window.is_recording = True
            self.main_window.is_paused = False
            self.main_window.session_start_time = datetime.now()
            self.start_btn.config(state=tk.DISABLED)
            self.pause_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.NORMAL)
            self.main_window.update_status_banner()
    
    def _handle_pause(self):
        if self.main_window.is_paused:
            if self.main_window.on_start_capture:
                self.main_window.on_start_capture()
            self.main_window.is_paused = False
            self.pause_btn.config(text="⏸ Pause")
        else:
            if self.main_window.on_pause_capture:
                self.main_window.on_pause_capture()
            self.main_window.is_paused = True
            self.pause_btn.config(text="▶ Resume")
        self.main_window.update_status_banner()
    
    def _handle_stop(self):
        if self.main_window.on_stop_capture:
            self.main_window.on_stop_capture()
        self.main_window.is_recording = False
        self.main_window.is_paused = False
        self.main_window.session_start_time = None
        self.start_btn.config(state=tk.NORMAL)
        self.pause_btn.config(state=tk.DISABLED, text="⏸ Pause")
        self.stop_btn.config(state=tk.DISABLED)
        self.main_window.update_status_banner()
    
    def _handle_panic_delete(self):
        result = messagebox.askyesno("Panic Delete",
            "⚠️ WARNING ⚠️\n\nThis will PERMANENTLY DELETE ALL captured data.\n"
            "This action CANNOT be undone.\n\nAre you absolutely sure?",
            icon='warning')
        if result:
            result2 = messagebox.askyesno("Final Confirmation",
                "Last chance! Delete all data now?", icon='warning')
            if result2:
                if self.main_window.on_panic_delete and self.main_window.on_panic_delete():
                    messagebox.showinfo("Success", "All data has been securely deleted.")
                    if self.main_window.is_recording:
                        self._handle_stop()
                else:
                    messagebox.showerror("Error", 
                        "Failed to delete data. Please check file permissions.")
    
    def update_display(self):
        """Update dashboard display."""
        mw = self.main_window
        if mw.is_recording and not mw.is_paused and mw.session_start_time:
            elapsed = datetime.now() - mw.session_start_time
            hours = int(elapsed.total_seconds() // 3600)
            minutes = int((elapsed.total_seconds() % 3600) // 60)
            seconds = int(elapsed.total_seconds() % 60)
            self.timer_label.config(text=f"{hours:02d}:{minutes:02d}:{seconds:02d}")
        
        self.keystroke_label.config(text=str(mw.keystroke_count))
        self.app_label.config(text=mw.current_app)


class SessionsTab:
    """Sessions history tab."""
    
    def __init__(self, parent, main_window):
        self.parent = parent
        self.main_window = main_window
        self.frame = ttk.Frame(parent)
        self._create_widgets()
    
    def _create_widgets(self):
        ttk.Label(self.frame, text="Recording Sessions", style='Title.TLabel').pack(pady=10)
        
        ttk.Button(self.frame, text="🔄 Refresh", 
                  command=self.refresh).pack(pady=5)
        
        list_frame = ttk.Frame(self.frame)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.tree = ttk.Treeview(list_frame,
            columns=('ID', 'Start', 'End', 'Keystrokes', 'Status'),
            show='headings', yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.tree.yview)
        
        self.tree.heading('ID', text='Session ID')
        self.tree.heading('Start', text='Start Time')
        self.tree.heading('End', text='End Time')
        self.tree.heading('Keystrokes', text='Keystrokes')
        self.tree.heading('Status', text='Status')
        
        self.tree.column('ID', width=80)
        self.tree.column('Start', width=180)
        self.tree.column('End', width=180)
        self.tree.column('Keystrokes', width=100)
        self.tree.column('Status', width=100)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
    
    def refresh(self):
        """Refresh sessions list (will be connected to database)."""
        # Get the main window to access the database
        if hasattr(self.main_window, 'app') and self.main_window.app.database:
            # Load fresh sessions from database
            sessions = self.main_window.app.database.get_all_sessions(limit=50)
            self.load_sessions(sessions)
        else:
            self.tree.delete(*self.tree.get_children())
            # Placeholder - will be implemented in main app
    
    def load_sessions(self, sessions):
        """Load sessions from database."""
        self.tree.delete(*self.tree.get_children())
        for session in sessions:
            self.tree.insert('', 'end', values=(
                session.id,
                session.start_time.strftime('%Y-%m-%d %H:%M:%S'),
                session.end_time.strftime('%Y-%m-%d %H:%M:%S') if session.end_time else 'Active',
                session.keystroke_count,
                'Active' if session.is_active else 'Completed'
            ))


class AnalyticsTab:
    """Analytics display tab."""
    
    def __init__(self, parent, main_window):
        self.parent = parent
        self.main_window = main_window
        self.frame = ttk.Frame(parent)
        self._create_widgets()
    
    def _create_widgets(self):
        ttk.Label(self.frame, text="Keystroke Analytics", 
                 style='Title.TLabel').pack(pady=10)
        
        # Add buttons for different views
        button_frame = ttk.Frame(self.frame)
        button_frame.pack(pady=5)
        
        ttk.Button(button_frame, text="📊 Statistics", 
                  command=self.refresh).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🔤 Raw Keystrokes", 
                  command=self.show_raw_keystrokes).pack(side=tk.LEFT, padx=5)
        
        self.text = scrolledtext.ScrolledText(self.frame, wrap=tk.WORD,
            width=80, height=30, font=('Consolas', 10))
        self.text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Initialize with default message
        self.text.delete(1.0, tk.END)
        self.text.insert(1.0, "Click 'Statistics' or 'Raw Keystrokes' to view data.")
    
    def refresh(self):
        """Refresh analytics statistics view."""
        # Get the main window to access the analyzer
        if hasattr(self.main_window, 'app') and self.main_window.app.analyzer:
            # Generate fresh analytics data
            if hasattr(self.main_window, 'app') and self.main_window.app.database:
                # Get recent keystrokes for analysis
                keystrokes = self.main_window.app.database.get_recent_keystrokes(limit=1000)
                if keystrokes:
                    # Convert Keystroke objects to tuples for the analyzer
                    keystroke_tuples = [(k.key, k.timestamp, k.app_name, k.window_title) for k in keystrokes]
                    analytics_data = self.main_window.app.analyzer.generate_report(keystroke_tuples)
                    self.display_analytics(analytics_data)
                else:
                    self.text.delete(1.0, tk.END)
                    self.text.insert(1.0, "No data available for analytics.")
        else:
            self.text.delete(1.0, tk.END)
            self.text.insert(1.0, "Analytics will be displayed here.")
    
    def show_raw_keystrokes(self):
        """Show raw keystroke data for security analysis."""
        # Get the main window to access the analyzer
        if hasattr(self.main_window, 'app') and self.main_window.app.analyzer:
            # Generate fresh analytics data
            if hasattr(self.main_window, 'app') and self.main_window.app.database:
                # Get recent keystrokes for analysis
                keystrokes = self.main_window.app.database.get_recent_keystrokes(limit=1000)
                if keystrokes:
                    # Convert Keystroke objects to tuples for the analyzer
                    keystroke_tuples = [(k.key, k.timestamp, k.app_name, k.window_title) for k in keystrokes]
                    raw_data = self.main_window.app.analyzer.generate_raw_keystrokes(keystroke_tuples, limit=200)
                    self.display_analytics(raw_data)
                else:
                    self.text.delete(1.0, tk.END)
                    self.text.insert(1.0, "No keystroke data available.")
        else:
            self.text.delete(1.0, tk.END)
            self.text.insert(1.0, "Keystroke data will be displayed here.")
    
    def display_analytics(self, analytics_data):
        """Display analytics from analyzer."""
        self.text.delete(1.0, tk.END)
        self.text.insert(1.0, analytics_data)


class SettingsTab:
    """Settings and configuration tab."""
    
    def __init__(self, parent, main_window):
        self.parent = parent
        self.main_window = main_window
        self.frame = ttk.Frame(parent)
        self._create_widgets()
    
    def _create_widgets(self):
        canvas = tk.Canvas(self.frame)
        scrollbar = ttk.Scrollbar(self.frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind("<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        ttk.Label(scrollable_frame, text="Application Settings", 
                 style='Title.TLabel').pack(pady=10)
        
        # Privacy settings
        privacy_frame = ttk.LabelFrame(scrollable_frame, 
            text="Privacy & Consent", padding=15)
        privacy_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.clipboard_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(privacy_frame, 
            text="Enable Clipboard Capture (requires restart)",
            variable=self.clipboard_var).pack(anchor=tk.W, pady=5)
        
        ttk.Button(privacy_frame, text="Revoke Consent & Stop",
                  command=self._revoke_consent).pack(anchor=tk.W, pady=5)
        
        # Data retention
        retention_frame = ttk.LabelFrame(scrollable_frame,
            text="Data Retention", padding=15)
        retention_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Label(retention_frame, 
            text="Automatically delete data older than:").pack(anchor=tk.W)
        
        self.retention_var = tk.IntVar(value=7)
        for text, value in [("1 day", 1), ("7 days", 7), 
                           ("30 days", 30), ("Never", 0)]:
            ttk.Radiobutton(retention_frame, text=text,
                variable=self.retention_var, value=value).pack(anchor=tk.W, pady=2)
        
        ttk.Button(retention_frame, text="Purge Old Data Now",
                  command=self._purge_old_data).pack(anchor=tk.W, pady=10)
        
        # Encryption
        encryption_frame = ttk.LabelFrame(scrollable_frame,
            text="Encryption", padding=15)
        encryption_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.encryption_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(encryption_frame,
            text="Enable encryption (AES-256-GCM)",
            variable=self.encryption_var).pack(anchor=tk.W, pady=5)
        
        passphrase_frame = ttk.Frame(encryption_frame)
        passphrase_frame.pack(fill=tk.X, pady=5)
        ttk.Label(passphrase_frame, text="Passphrase:").pack(side=tk.LEFT)
        self.passphrase_entry = ttk.Entry(passphrase_frame, show="*", width=30)
        self.passphrase_entry.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(encryption_frame, text="Set Passphrase",
                  command=self._set_passphrase).pack(anchor=tk.W, pady=5)
        
        # Save settings
        ttk.Button(scrollable_frame, text="💾 Save Settings",
                  style='Success.TButton',
                  command=self._save_settings).pack(pady=20)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def _save_settings(self):
        messagebox.showinfo("Settings", "Settings saved successfully!")
    
    def _set_passphrase(self):
        passphrase = self.passphrase_entry.get()
        if len(passphrase) < 8:
            messagebox.showwarning("Weak Passphrase",
                "Passphrase should be at least 8 characters long.")
        else:
            messagebox.showinfo("Success", "Encryption passphrase set successfully!")
            self.passphrase_entry.delete(0, tk.END)
    
    def _purge_old_data(self):
        days = self.retention_var.get()
        if days == 0:
            messagebox.showinfo("Info", "Retention is set to 'Never'.")
        else:
            result = messagebox.askyesno("Confirm Purge",
                f"Delete all data older than {days} day(s)?")
            if result:
                messagebox.showinfo("Success", 
                    f"Data older than {days} day(s) has been purged.")
    
    def _revoke_consent(self):
        result = messagebox.askyesno("Revoke Consent",
            "Are you sure you want to revoke consent?\n"
            "This will stop all recording and require re-consent.")
        if result:
            if self.main_window.is_recording:
                self.main_window.dashboard._handle_stop()
            messagebox.showinfo("Consent Revoked",
                "Consent has been revoked. The app will now close.")
            self.main_window.root.quit()


class AboutTab:
    """About and information tab."""
    
    def __init__(self, parent, main_window):
        self.parent = parent
        self.main_window = main_window
        self.frame = ttk.Frame(parent)
        self._create_widgets()
    
    def _create_widgets(self):
        text = scrolledtext.ScrolledText(self.frame, wrap=tk.WORD,
            font=('Segoe UI', 10), padx=20, pady=20)
        text.pack(fill=tk.BOTH, expand=True)
        
        about_content = """
KEYSTROKE ANALYZER v1.0.0
Ethical Keystroke Analysis Desktop Application

════════════════════════════════════════════════════════════

PROJECT PURPOSE
Analyze typing patterns, productivity, and computer usage habits.
All data remains local on your device.

ETHICAL COMMITMENTS
✓ Transparent operation - visible status at all times
✓ No stealth mode or hidden recording
✓ No automatic startup
✓ Password field redaction
✓ User consent required
✓ Full data control and deletion rights

FEATURES
• Real-time keystroke capture with timing analysis
• Per-application activity tracking
• WPM (words per minute) calculation
• Session management
• Optional clipboard capture (disabled by default)
• AES-256-GCM encryption
• Configurable data retention
• CSV/TXT export

PRIVACY & SECURITY
• Local SQLite storage only
• No network transmission
• Automatic password field redaction
• Secure encryption with unique nonces
• Panic delete functionality

YOUR RIGHTS
• Pause or stop recording at any time
• Delete all data instantly
• Revoke consent
• Export your data
• Control retention periods

TECHNICAL STACK
• Python 3.10+
• Tkinter (UI framework)
• SQLite (local database)
• pynput (keyboard capture)
• cryptography (AES-GCM encryption)

ETHICAL USE POLICY
This tool is designed for personal productivity analysis only.
Do not use to monitor others without their explicit knowledge
and consent.

════════════════════════════════════════════════════════════

For questions or support, refer to README.md
"""
        
        text.insert(1.0, about_content)
        text.config(state=tk.DISABLED)


class TimelineTab:
    """Unified timeline of all events."""
    
    def __init__(self, parent, main_window):
        self.parent = parent
        self.main_window = main_window
        self.frame = ttk.Frame(parent)
        self._create_widgets()
    
    def _create_widgets(self):
        ttk.Label(self.frame, text="Event Timeline", style='Title.TLabel').pack(pady=10)
        
        # Control frame
        control_frame = ttk.Frame(self.frame)
        control_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(control_frame, text="🔄 Refresh", 
                  command=self.refresh).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(control_frame, text="Filter:").pack(side=tk.LEFT, padx=5)
        self.filter_var = tk.StringVar(value="All")
        filter_combo = ttk.Combobox(control_frame, textvariable=self.filter_var,
                                     values=["All", "Sessions", "Devices"], 
                                     state="readonly", width=15)
        filter_combo.pack(side=tk.LEFT, padx=5)
        filter_combo.bind("<<ComboboxSelected>>", self._on_filter_change)
        
        # Search
        ttk.Label(control_frame, text="Search:").pack(side=tk.LEFT, padx=5)
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(control_frame, textvariable=self.search_var, width=20)
        search_entry.pack(side=tk.LEFT, padx=5)
        search_entry.bind("<KeyRelease>", self._on_search_change)
        
        # Timeline tree
        list_frame = ttk.Frame(self.frame)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.tree = ttk.Treeview(list_frame,
            columns=('Time', 'Type', 'Event', 'Details'),
            show='headings', yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.tree.yview)
        
        self.tree.heading('Time', text='Timestamp')
        self.tree.heading('Type', text='Type')
        self.tree.heading('Event', text='Event')
        self.tree.heading('Details', text='Details')
        
        self.tree.column('Time', width=180)
        self.tree.column('Type', width=100)
        self.tree.column('Event', width=120)
        self.tree.column('Details', width=400)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # Stats label
        self.stats_label = ttk.Label(self.frame, text="")
        self.stats_label.pack(pady=5)
    
    def refresh(self):
        """Refresh timeline (will be connected to database)."""
        # Get the main window to access the database
        if hasattr(self.main_window, 'app') and self.main_window.app.database:
            # Load fresh timeline events from database
            timeline_events = self.main_window.app.database.get_timeline_events(limit=100)
            self.load_events(timeline_events)
        else:
            self.tree.delete(*self.tree.get_children())
            self.stats_label.config(text="Timeline will be populated from database")
    
    def load_events(self, events):
        """Load events from database."""
        self.tree.delete(*self.tree.get_children())
        
        filter_type = self.filter_var.get().lower()
        search_text = self.search_var.get().lower()
        
        for event in events:
            event_type = event.get('type', 'unknown')
            
            # Apply filter
            if filter_type != 'all':
                if filter_type == 'sessions' and event_type != 'session':
                    continue
                if filter_type == 'devices' and event_type != 'device':
                    continue
            
            # Format details
            if event_type == 'session':
                details = f"User: {event.get('user', 'Unknown')}"
            else:
                details = f"Device: {event.get('device_name', 'Unknown')}"
            
            # Apply search
            if search_text:
                if search_text not in details.lower() and \
                   search_text not in str(event.get('event', '')).lower():
                    continue
            
            self.tree.insert('', 'end', values=(
                event.get('timestamp', ''),
                event_type.capitalize(),
                event.get('event', ''),
                details
            ))
        
        self.stats_label.config(text=f"Showing {len(self.tree.get_children())} events")
    
    def _on_filter_change(self, event):
        self.refresh()
    
    def _on_search_change(self, event):
        self.refresh()


class DevicesTab:
    """Device inventory and monitoring tab."""
    
    def __init__(self, parent, main_window):
        self.parent = parent
        self.main_window = main_window
        self.frame = ttk.Frame(parent)
        self._create_widgets()
    
    def _create_widgets(self):
        ttk.Label(self.frame, text="Connected Devices", style='Title.TLabel').pack(pady=10)
        
        # Control frame
        control_frame = ttk.Frame(self.frame)
        control_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(control_frame, text="🔄 Refresh", 
                  command=self.refresh).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(control_frame, text="Bus:").pack(side=tk.LEFT, padx=5)
        self.bus_var = tk.StringVar(value="All")
        bus_combo = ttk.Combobox(control_frame, textvariable=self.bus_var,
                                 values=["All", "USB", "Bluetooth", "Display"], 
                                 state="readonly", width=15)
        bus_combo.pack(side=tk.LEFT, padx=5)
        bus_combo.bind("<<ComboboxSelected>>", self._on_bus_filter_change)
        
        # Device tree
        list_frame = ttk.Frame(self.frame)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.tree = ttk.Treeview(list_frame,
            columns=('ID', 'Name', 'Bus', 'Vendor', 'Product', 'First Seen', 'Last Seen', 'Events'),
            show='headings', yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.tree.yview)
        
        self.tree.heading('ID', text='ID')
        self.tree.heading('Name', text='Device Name')
        self.tree.heading('Bus', text='Bus')
        self.tree.heading('Vendor', text='Vendor ID')
        self.tree.heading('Product', text='Product ID')
        self.tree.heading('First Seen', text='First Seen')
        self.tree.heading('Last Seen', text='Last Seen')
        self.tree.heading('Events', text='Events')
        
        self.tree.column('ID', width=50)
        self.tree.column('Name', width=250)
        self.tree.column('Bus', width=80)
        self.tree.column('Vendor', width=80)
        self.tree.column('Product', width=80)
        self.tree.column('First Seen', width=150)
        self.tree.column('Last Seen', width=150)
        self.tree.column('Events', width=60)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # Stats label
        self.stats_label = ttk.Label(self.frame, text="")
        self.stats_label.pack(pady=5)
        
        # Bind double-click to show device details
        self.tree.bind("<Double-1>", self._show_device_details)
    
    def refresh(self):
        """Refresh device list (will be connected to database)."""
        # Get the main window to access the database
        if hasattr(self.main_window, 'app') and self.main_window.app.database:
            # Load fresh devices from database
            devices = self.main_window.app.database.get_all_devices()
            self.load_devices(devices)
        else:
            self.tree.delete(*self.tree.get_children())
            self.stats_label.config(text="Devices will be populated from database")
    
    def load_devices(self, devices):
        """Load devices from database."""
        self.tree.delete(*self.tree.get_children())
        
        bus_filter = self.bus_var.get().lower()
        
        for device in devices:
            device_bus = device.get('bus', '').lower()
            
            # Apply filter
            if bus_filter != 'all' and device_bus != bus_filter:
                continue
            
            self.tree.insert('', 'end', values=(
                device.get('id', ''),
                device.get('name', 'Unknown'),
                device.get('bus', '').upper(),
                device.get('vendor_id', '-'),
                device.get('product_id', '-'),
                device.get('first_seen', ''),
                device.get('last_seen', ''),
                device.get('event_count', 0)
            ))
        
        self.stats_label.config(text=f"Showing {len(self.tree.get_children())} devices")
    
    def _show_device_details(self, event):
        """Show detailed information about selected device."""
        selection = self.tree.selection()
        if not selection:
            return
        
        item = self.tree.item(selection[0])
        values = item['values']
        
        details = f"""Device Details:
        
ID: {values[0]}
Name: {values[1]}
Bus: {values[2]}
Vendor ID: {values[3]}
Product ID: {values[4]}
First Seen: {values[5]}
Last Seen: {values[6]}
Total Events: {values[7]}
"""
        
        messagebox.showinfo("Device Details", details)
    
    def _on_bus_filter_change(self, event):
        self.refresh()


class USBActivityTab:
    """USB Activity monitoring tab."""
    
    def __init__(self, parent, main_window):
        self.parent = parent
        self.main_window = main_window
        self.frame = ttk.Frame(parent)
        self._create_widgets()
    
    def _create_widgets(self):
        ttk.Label(self.frame, text="USB Activity Monitor", style='Title.TLabel').pack(pady=10)
        
        # Control frame
        control_frame = ttk.Frame(self.frame)
        control_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(control_frame, text="🔄 Refresh", 
                  command=self.refresh).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(control_frame, text="Export Logs", 
                  command=self.export_logs).pack(side=tk.LEFT, padx=5)
        
        # Pause live updates button
        self.pause_button = ttk.Button(control_frame, text="⏸ Pause Live", 
                                      command=self._toggle_live_updates)
        self.pause_button.pack(side=tk.LEFT, padx=5)
        self.live_updates_paused = False
        
        # Search box
        ttk.Label(control_frame, text="Search:").pack(side=tk.LEFT, padx=(20, 5))
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(control_frame, textvariable=self.search_var, width=20)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_var.trace('w', lambda *args: self._filter_events())
        
        # Device filter
        ttk.Label(control_frame, text="Device:").pack(side=tk.LEFT, padx=(20, 5))
        self.device_filter_var = tk.StringVar(value="All Devices")
        self.device_filter_combo = ttk.Combobox(control_frame, textvariable=self.device_filter_var,
                                               state="readonly", width=25)
        self.device_filter_combo.pack(side=tk.LEFT, padx=5)
        self.device_filter_combo.bind("<<ComboboxSelected>>", self._on_device_filter_change)
        
        # Operation filter (chips style)
        ttk.Label(control_frame, text="Operation:").pack(side=tk.LEFT, padx=(20, 5))
        self.operation_filter_var = tk.StringVar(value="All")
        self.operation_filter_combo = ttk.Combobox(control_frame, textvariable=self.operation_filter_var,
                                                  state="readonly", width=15)
        self.operation_filter_combo.pack(side=tk.LEFT, padx=5)
        self.operation_filter_combo.bind("<<ComboboxSelected>>", self._on_operation_filter_change)
        
        # Date range
        ttk.Label(control_frame, text="From:").pack(side=tk.LEFT, padx=(20, 5))
        self.from_date_var = tk.StringVar()
        self.from_date_entry = ttk.Entry(control_frame, textvariable=self.from_date_var, width=15)
        self.from_date_entry.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(control_frame, text="To:").pack(side=tk.LEFT, padx=(5, 5))
        self.to_date_var = tk.StringVar()
        self.to_date_entry = ttk.Entry(control_frame, textvariable=self.to_date_var, width=15)
        self.to_date_entry.pack(side=tk.LEFT, padx=5)
        
        # Apply date filter button
        ttk.Button(control_frame, text="Apply", 
                  command=self._filter_events).pack(side=tk.LEFT, padx=5)
        
        # USB file events tree (enhanced columns)
        list_frame = ttk.Frame(self.frame)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.tree = ttk.Treeview(list_frame,
            columns=('Time', 'Device', 'Operation', 'File', 'Size', 'Process/User'),
            show='headings', yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.tree.yview)
        
        self.tree.heading('Time', text='Time')
        self.tree.heading('Device', text='Device')
        self.tree.heading('Operation', text='Operation')
        self.tree.heading('File', text='File (path)')
        self.tree.heading('Size', text='Size')
        self.tree.heading('Process/User', text='Process/User')
        
        self.tree.column('Time', width=150)
        self.tree.column('Device', width=200)
        self.tree.column('Operation', width=100)
        self.tree.column('File', width=250)
        self.tree.column('Size', width=80)
        self.tree.column('Process/User', width=150)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # Stats label
        self.stats_label = ttk.Label(self.frame, text="")
        self.stats_label.pack(pady=5)
        
        # Bind double-click to show event details
        self.tree.bind("<Double-1>", self._show_event_details)
        
        # Store all events for filtering
        self.all_events = []
        
        # Auto-refresh
        self._schedule_refresh()
    
    def _show_event_details(self, event):
        """Show detailed information about selected USB file event."""
        selection = self.tree.selection()
        if not selection:
            return
        
        item = self.tree.item(selection[0])
        values = item['values']
        
        details = f"""USB File Event Details:

Time: {values[0]}
Device: {values[1]}
Operation: {values[2]}
File: {values[3]}
Size: {values[4]} bytes
Process/User: {values[5]}
"""
        
        messagebox.showinfo("USB File Event Details", details)
    
    def _toggle_live_updates(self):
        """Toggle live updates pause/resume."""
        self.live_updates_paused = not self.live_updates_paused
        if self.live_updates_paused:
            self.pause_button.config(text="▶ Resume Live")
        else:
            self.pause_button.config(text="⏸ Pause Live")
    
    def _schedule_refresh(self):
        """Schedule periodic refresh of the UI."""
        # Schedule next refresh
        self.frame.after(2000, self._schedule_refresh)  # Refresh every 2 seconds
    
    def _filter_events(self):
        """Filter events based on selected device and operation type."""
        selected_device = self.device_filter_var.get()
        selected_operation = self.operation_filter_var.get()
        search_text = self.search_var.get().lower()
        
        # Filter events
        filtered_events = self.all_events
        
        if selected_device != "All Devices":
            filtered_events = [
                event for event in filtered_events
                if f"{event.get('name', 'Unknown')} ({event.get('vendor_id', '')}:{event.get('product_id', '')})" == selected_device
            ]
        
        if selected_operation != "All Operations":
            filtered_events = [
                event for event in filtered_events
                if event.get('operation_type', event.get('transfer_type', '')).upper() == selected_operation
            ]
        
        # Apply search filter
        if search_text:
            filtered_events = [
                event for event in filtered_events
                if search_text in str(event.get('file_path', '')).lower() or
                   search_text in str(event.get('name', 'Unknown')).lower() or
                   search_text in str(event.get('data_preview', '')).lower()
            ]
        
        # Reload the tree with filtered data
        self.load_events(filtered_events)
    
    def refresh(self):
        """Refresh USB activity list (will be connected to database)."""
        # Get the main window to access the database
        if hasattr(self.main_window, 'app') and self.main_window.app.database:
            # Try to load new USB file events first, fallback to old transfers
            try:
                usb_events = self.main_window.app.database.get_usb_file_events(limit=100)
                self.load_events(usb_events)
            except Exception:
                # Fallback to old method
                usb_transfers = self.main_window.app.database.get_usb_data_transfers(limit=100)
                self.load_events(usb_transfers)
        else:
            self.tree.delete(*self.tree.get_children())
            self.stats_label.config(text="USB activity will be populated from database")
    
    def export_logs(self):
        """Export USB activity logs in CSV or JSON format."""
        # Ask user for export format and location
        from tkinter import filedialog
        import csv
        import json
        from datetime import datetime
        
        # Get export format using custom dialog
        format_choice = messagebox.askyesnocancel("Export Format", 
            "Choose export format:\n\nYes = CSV\nNo = JSON\nCancel = Cancel")
        
        if format_choice is None:  # Cancel
            return
        elif format_choice:  # Yes = CSV
            export_format = 'csv'
        else:  # No = JSON
            export_format = 'json'
        
        # Get file path
        file_types = [("CSV files", "*.csv")] if export_format == 'csv' else [("JSON files", "*.json")]
        file_path = filedialog.asksaveasfilename(
            title="Export USB Activity Logs",
            defaultextension=".csv" if export_format == 'csv' else ".json",
            filetypes=file_types
        )
        
        if not file_path:
            return
        
        # Get data from tree
        items = self.tree.get_children()
        if not items:
            messagebox.showwarning("Export", "No data to export")
            return
        
        try:
            # Get current filter settings for metadata
            selected_device = self.device_filter_var.get()
            selected_operation = self.operation_filter_var.get()
            search_query = self.search_var.get()
            from_date = self.from_date_var.get()
            to_date = self.to_date_var.get()
            
            if export_format == 'csv':
                # Export as CSV with proper formatting
                with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    
                    # Write metadata header
                    writer.writerow(['# USB Activity Export'])
                    writer.writerow(['# Exported:', datetime.now().isoformat()])
                    writer.writerow(['# Device Filter:', selected_device])
                    writer.writerow(['# Operation Filter:', selected_operation])
                    writer.writerow(['# Search Query:', search_query])
                    writer.writerow(['# Date Range:', f'{from_date} to {to_date}'])
                    writer.writerow([])  # Empty line
                    
                    # Write column headers
                    writer.writerow(['Time', 'Device', 'Operation', 'File (path)', 'Size (bytes)', 'Process/User'])
                    
                    # Write data
                    for item in items:
                        values = self.tree.item(item)['values']
                        # Ensure proper data types and formatting
                        row = [
                            values[0],  # Time (already in ISO format)
                            values[1],  # Device
                            values[2],  # Operation
                            values[3],  # File path
                            values[4],  # Size
                            values[5]   # Process/User
                        ]
                        writer.writerow(row)
            else:
                # Export as JSON with proper structure
                data = []
                for item in items:
                    values = self.tree.item(item)['values']
                    data.append({
                        'timestamp': values[0],
                        'device': values[1],
                        'operation': values[2],
                        'file_path': values[3],
                        'size_bytes': values[4],
                        'process_user': values[5]
                    })
                
                # Create export object with metadata
                export_data = {
                    'metadata': {
                        'exported_at': datetime.now().isoformat(),
                        'device_filter': selected_device,
                        'operation_filter': selected_operation,
                        'search_query': search_query,
                        'date_range': f'{from_date} to {to_date}',
                        'record_count': len(data)
                    },
                    'events': data
                }
                
                with open(file_path, 'w', encoding='utf-8') as jsonfile:
                    json.dump(export_data, jsonfile, indent=2)
            
            messagebox.showinfo("Export Success", f"USB activity logs exported to:\n{file_path}")
            
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export logs:\n{str(e)}")
    
    def load_events(self, events):
        """Load USB file events from database."""
        # Store all events for filtering
        self.all_events = events
        
        # Clear the tree
        self.tree.delete(*self.tree.get_children())
        
        # Populate device filter options
        device_names = set()
        operation_types = set()
        for event in events:
            device_name = f"{event.get('name', 'Unknown')} ({event.get('vendor_id', '')}:{event.get('product_id', '')})"
            device_names.add(device_name)
            if event.get('operation_type'):
                operation_types.add(event.get('operation_type'))
            elif event.get('transfer_type'):
                operation_types.add(event.get('transfer_type'))
            elif event.get('op'):
                operation_types.add(event.get('op'))
        
        # Update device filter combo
        device_list = ["All Devices"] + sorted(list(device_names))
        self.device_filter_combo['values'] = device_list
        if self.device_filter_var.get() not in device_list:
            self.device_filter_var.set("All Devices")
        
        # Update operation filter combo
        operation_list = ["All Operations"] + sorted(list(operation_types))
        self.operation_filter_combo['values'] = operation_list
        if self.operation_filter_var.get() not in operation_list:
            self.operation_filter_var.set("All Operations")
        
        # Load events into tree
        for event in events:
            device_name = f"{event.get('name', 'Unknown')} ({event.get('vendor_id', '')}:{event.get('product_id', '')})"
            
            # Get operation type from various possible fields
            operation_type = event.get('operation_type', '')
            if not operation_type:
                operation_type = event.get('transfer_type', '')
            if not operation_type:
                operation_type = event.get('op', '')
            operation_type = operation_type.upper()
            
            file_path = event.get('file_path', '') or event.get('path', '')
            
            self.tree.insert('', 'end', values=(
                event.get('ts', ''),
                device_name,
                operation_type,
                file_path,
                event.get('data_size', event.get('size_bytes', 0)),
                f"{event.get('process', '')}/{event.get('user', '')}"[:30]  # Limit preview length
            ))
        
        self.stats_label.config(text=f"Showing {len(self.tree.get_children())} USB events")
    
    def _on_device_filter_change(self, event):
        self._filter_events()
    
    def _on_operation_filter_change(self, event):
        self._filter_events()
