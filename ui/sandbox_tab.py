"""
Sandbox tab for malware scan results and security events.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from typing import List, Dict, Optional


class SandboxTab:
    """Sandbox tab for displaying malware scan results and security events."""
    
    def __init__(self, parent, main_window):
        self.parent = parent
        self.main_window = main_window
        self.frame = ttk.Frame(parent)
        self._create_widgets()
    
    def _create_widgets(self):
        """Create all widgets for the sandbox tab."""
        # Title
        ttk.Label(self.frame, text="Malware Sandbox", style='Title.TLabel').pack(pady=10)
        
        # Summary cards
        self._create_summary_cards()
        
        # Control frame
        control_frame = ttk.Frame(self.frame)
        control_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(control_frame, text="🔄 Refresh", 
                  command=self.refresh).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(control_frame, text="Export Results", 
                  command=self.export_results).pack(side=tk.LEFT, padx=5)
        
        # Search box
        ttk.Label(control_frame, text="Search:").pack(side=tk.LEFT, padx=(20, 5))
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(control_frame, textvariable=self.search_var, width=20)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_var.trace('w', lambda *args: self._filter_results())
        
        # Device filter
        ttk.Label(control_frame, text="Device:").pack(side=tk.LEFT, padx=(20, 5))
        self.device_filter_var = tk.StringVar(value="All Devices")
        self.device_filter_combo = ttk.Combobox(control_frame, textvariable=self.device_filter_var,
                                               state="readonly", width=25)
        self.device_filter_combo.pack(side=tk.LEFT, padx=5)
        self.device_filter_combo.bind("<<ComboboxSelected>>", lambda e: self._filter_results())
        
        # Verdict filter (chips style)
        ttk.Label(control_frame, text="Verdict:").pack(side=tk.LEFT, padx=(20, 5))
        self.verdict_filter_var = tk.StringVar(value="All")
        self.verdict_filter_combo = ttk.Combobox(control_frame, textvariable=self.verdict_filter_var,
                                                state="readonly", width=15)
        self.verdict_filter_combo.pack(side=tk.LEFT, padx=5)
        self.verdict_filter_combo.bind("<<ComboboxSelected>>", lambda e: self._filter_results())
        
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
                  command=self._filter_results).pack(side=tk.LEFT, padx=5)
        
        # Results tree
        self._create_results_tree()
        
        # Stats label
        self.stats_label = ttk.Label(self.frame, text="")
        self.stats_label.pack(pady=5)
        
        # Store all results for filtering
        self.all_results = []
        
        # Auto-refresh
        self._schedule_refresh()
    
    def _create_summary_cards(self):
        """Create summary cards for scan statistics."""
        summary_frame = ttk.Frame(self.frame)
        summary_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Scanned files card
        scanned_card = ttk.LabelFrame(summary_frame, text="Files Scanned", padding=10)
        scanned_card.grid(row=0, column=0, padx=5, pady=5, sticky='nsew')
        self.scanned_count_label = ttk.Label(scanned_card, text="0", style='Stat.TLabel')
        self.scanned_count_label.pack()
        
        # Infected files card
        infected_card = ttk.LabelFrame(summary_frame, text="Infected", padding=10)
        infected_card.grid(row=0, column=1, padx=5, pady=5, sticky='nsew')
        self.infected_count_label = ttk.Label(infected_card, text="0", style='Stat.TLabel')
        self.infected_count_label.pack()
        
        # Suspicious files card
        suspicious_card = ttk.LabelFrame(summary_frame, text="Suspicious", padding=10)
        suspicious_card.grid(row=0, column=2, padx=5, pady=5, sticky='nsew')
        self.suspicious_count_label = ttk.Label(suspicious_card, text="0", style='Stat.TLabel')
        self.suspicious_count_label.pack()
        
        # Quarantined files card
        quarantined_card = ttk.LabelFrame(summary_frame, text="Quarantined", padding=10)
        quarantined_card.grid(row=0, column=3, padx=5, pady=5, sticky='nsew')
        self.quarantined_count_label = ttk.Label(quarantined_card, text="0", style='Stat.TLabel')
        self.quarantined_count_label.pack()
        
        summary_frame.columnconfigure(0, weight=1)
        summary_frame.columnconfigure(1, weight=1)
        summary_frame.columnconfigure(2, weight=1)
        summary_frame.columnconfigure(3, weight=1)
    
    def _create_results_tree(self):
        """Create the tree view for scan results."""
        list_frame = ttk.Frame(self.frame)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.tree = ttk.Treeview(list_frame,
            columns=('Time', 'Device', 'Verdict', 'File', 'Size', 'Engine/Rule', 'Actions'),
            show='headings', yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.tree.yview)
        
        self.tree.heading('Time', text='Time')
        self.tree.heading('Device', text='Device')
        self.tree.heading('Verdict', text='Verdict')
        self.tree.heading('File', text='File Path')
        self.tree.heading('Size', text='Size')
        self.tree.heading('Engine/Rule', text='Engine/Rule')
        self.tree.heading('Actions', text='Actions')
        
        self.tree.column('Time', width=150)
        self.tree.column('Device', width=150)
        self.tree.column('Verdict', width=100)
        self.tree.column('File', width=250)
        self.tree.column('Size', width=80)
        self.tree.column('Engine/Rule', width=120)
        self.tree.column('Actions', width=100)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # Bind double-click to show result details
        self.tree.bind("<Double-1>", self._show_result_details)
    
    def _show_result_details(self, event):
        """Show detailed information about selected scan result."""
        selection = self.tree.selection()
        if not selection:
            return
        
        item = self.tree.item(selection[0])
        values = item['values']
        
        details = f"""Scan Result Details:

Time: {values[0]}
Device: {values[1]}
Verdict: {values[2]}
File: {values[3]}
Size: {values[4]} bytes
Engine/Rule: {values[5]}
"""
        
        messagebox.showinfo("Scan Result Details", details)
    
    def _schedule_refresh(self):
        """Schedule periodic refresh of the UI."""
        # Schedule next refresh
        self.frame.after(5000, self._schedule_refresh)  # Refresh every 5 seconds
    
    def _filter_results(self):
        """Filter results based on selected filters."""
        # In a real implementation, this would filter the displayed results
        # For now, we'll just refresh the data
        self.refresh()
    
    def refresh(self):
        """Refresh sandbox data (will be connected to database)."""
        # In a real implementation, this would fetch fresh data from the database
        # For now, we'll just update the UI with placeholder data
        self._update_summary_cards()
        self._update_results_list()
    
    def _update_summary_cards(self):
        """Update summary cards with statistics."""
        # In a real implementation, this would fetch data from the database
        # For now, we'll use placeholder values
        self.scanned_count_label.config(text="0")
        self.infected_count_label.config(text="0")
        self.suspicious_count_label.config(text="0")
        self.quarantined_count_label.config(text="0")
    
    def _update_results_list(self):
        """Update results list with scan results."""
        # Clear the tree
        self.tree.delete(*self.tree.get_children())
        
        # In a real implementation, this would fetch data from the database
        # For now, we'll use placeholder data
        self.stats_label.config(text="No scan results available")
    
    def load_results(self, results: List[Dict]):
        """Load scan results from database."""
        # Store all results for filtering
        self.all_results = results
        
        # Clear the tree
        self.tree.delete(*self.tree.get_children())
        
        # Populate device filter options
        device_names = set()
        verdict_types = set()
        for result in results:
            device_name = f"{result.get('device_name', 'Unknown')} ({result.get('vendor_id', '')}:{result.get('product_id', '')})"
            device_names.add(device_name)
            verdict_types.add(result.get('verdict', 'unknown'))
        
        # Update device filter combo
        device_list = ["All Devices"] + sorted(list(device_names))
        self.device_filter_combo['values'] = device_list
        if self.device_filter_var.get() not in device_list:
            self.device_filter_var.set("All Devices")
        
        # Update verdict filter combo
        verdict_list = ["All"] + sorted(list(verdict_types))
        self.verdict_filter_combo['values'] = verdict_list
        if self.verdict_filter_var.get() not in verdict_list:
            self.verdict_filter_var.set("All")
        
        # Load results into tree
        for result in results:
            device_name = f"{result.get('device_name', 'Unknown')} ({result.get('vendor_id', '')}:{result.get('product_id', '')})"
            verdict = result.get('verdict', 'unknown').capitalize()
            engine_rule = result.get('engine', '') or result.get('rule_name', '')
            
            # Format file size
            size_bytes = result.get('size_bytes', 0)
            if size_bytes > 1024 * 1024:
                size_str = f"{size_bytes / (1024*1024):.1f} MB"
            elif size_bytes > 1024:
                size_str = f"{size_bytes / 1024:.1f} KB"
            else:
                size_str = f"{size_bytes} B"
            
            item_id = self.tree.insert('', 'end', values=(
                result.get('ts', ''),
                device_name,
                verdict,
                result.get('path', '')[:50] + "..." if len(result.get('path', '')) > 50 else result.get('path', ''),
                size_str,
                engine_rule,
                "Actions"  # Placeholder for actions column
            ))
            
            # Color code verdicts
            if verdict.lower() == 'infected':
                self.tree.tag_configure('infected', background='#ffebee')
                self.tree.item(item_id, tags=('infected',))
            elif verdict.lower() == 'suspicious':
                self.tree.tag_configure('suspicious', background='#fff3e0')
                self.tree.item(item_id, tags=('suspicious',))
            elif verdict.lower() == 'error':
                self.tree.tag_configure('error', background='#fce4ec')
                self.tree.item(item_id, tags=('error',))
        
        self.stats_label.config(text=f"Showing {len(self.tree.get_children())} scan results")
    
    def export_results(self):
        """Export scan results to CSV or JSON."""
        # In a real implementation, this would export the data
        messagebox.showinfo("Export", "Export functionality would be implemented here")
    
    def update_security_events(self, events: List[Dict]):
        """Update security events display."""
        # In a real implementation, this would update the security events display
        pass