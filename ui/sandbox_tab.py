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
        # Make card clickable
        scanned_card.bind("<Button-1>", lambda e: self._show_files_by_category("scanned"))
        self.scanned_count_label.bind("<Button-1>", lambda e: self._show_files_by_category("scanned"))
        
        # Infected files card
        infected_card = ttk.LabelFrame(summary_frame, text="Infected", padding=10)
        infected_card.grid(row=0, column=1, padx=5, pady=5, sticky='nsew')
        self.infected_count_label = ttk.Label(infected_card, text="0", style='Stat.TLabel')
        self.infected_count_label.pack()
        # Make card clickable
        infected_card.bind("<Button-1>", lambda e: self._show_files_by_category("infected"))
        self.infected_count_label.bind("<Button-1>", lambda e: self._show_files_by_category("infected"))
        
        # Suspicious files card
        suspicious_card = ttk.LabelFrame(summary_frame, text="Suspicious", padding=10)
        suspicious_card.grid(row=0, column=2, padx=5, pady=5, sticky='nsew')
        self.suspicious_count_label = ttk.Label(suspicious_card, text="0", style='Stat.TLabel')
        self.suspicious_count_label.pack()
        # Make card clickable
        suspicious_card.bind("<Button-1>", lambda e: self._show_files_by_category("suspicious"))
        self.suspicious_count_label.bind("<Button-1>", lambda e: self._show_files_by_category("suspicious"))
        
        # Quarantined files card
        quarantined_card = ttk.LabelFrame(summary_frame, text="Quarantined", padding=10)
        quarantined_card.grid(row=0, column=3, padx=5, pady=5, sticky='nsew')
        self.quarantined_count_label = ttk.Label(quarantined_card, text="0", style='Stat.TLabel')
        self.quarantined_count_label.pack()
        # Make card clickable
        quarantined_card.bind("<Button-1>", lambda e: self._show_files_by_category("quarantined"))
        self.quarantined_count_label.bind("<Button-1>", lambda e: self._show_files_by_category("quarantined"))
        
        # Configure cursor for all clickable elements
        for widget in [scanned_card, infected_card, suspicious_card, quarantined_card,
                      self.scanned_count_label, self.infected_count_label,
                      self.suspicious_count_label, self.quarantined_count_label]:
            widget.configure(cursor="hand2")
        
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
    
    def _show_files_by_category(self, category: str):
        """Show files filtered by category when a summary card is clicked."""
        # Map categories to verdicts
        category_map = {
            "scanned": None,  # Show all files
            "infected": "infected",
            "suspicious": "suspicious",
            "quarantined": None  # Will filter by quarantine_path later
        }
        
        # Get the database
        if not (hasattr(self.main_window, 'app') and self.main_window.app.database):
            messagebox.showerror("Error", "Database not available")
            return
        
        try:
            # Get filtered results
            db = self.main_window.app.database
            if category == "scanned":
                # For scanned files, we show all results
                results = db.get_scan_results(limit=100)
            elif category == "quarantined":
                # For quarantined files, filter by non-null quarantine_path
                all_results = db.get_scan_results(limit=100)
                results = [r for r in all_results if r.get('quarantine_path')]
            else:
                # For infected/suspicious, filter by verdict
                verdict = category_map.get(category)
                if verdict:
                    results = db.get_scan_results(verdict=verdict, limit=100)
                else:
                    results = db.get_scan_results(limit=100)
            
            # Load the filtered results
            self.load_results(results)
            
            # Update stats label
            self.stats_label.config(text=f"Showing {len(results)} {category} files")
            
            # Update verdict filter to match the selected category (except for quarantined)
            if category in category_map and category_map[category] and category != "quarantined":
                self.verdict_filter_var.set(category.capitalize())
            elif category == "quarantined":
                self.verdict_filter_var.set("Quarantined")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load {category} files: {e}")
            import traceback
            traceback.print_exc()
    
    def _show_result_details(self, event):
        """Show detailed information about selected scan result."""
        selection = self.tree.selection()
        if not selection:
            return
        
        item = self.tree.item(selection[0])
        values = item['values']
        
        # Find the full result data
        file_path = values[3]
        full_result = None
        for result in self.all_results:
            if result.get('path', '').endswith(file_path.split('...')[-1]) or result.get('path') == file_path:
                full_result = result
                break
        
        if full_result:
            # Create detailed view with more information
            details = f"""Scan Result Details:

Time: {full_result.get('ts', 'N/A')}
Device: {full_result.get('device_name', 'Unknown')} ({full_result.get('vendor_id', '')}:{full_result.get('product_id', '')})
Verdict: {full_result.get('verdict', 'unknown').capitalize()}
File Path: {full_result.get('path', 'N/A')}
File Size: {full_result.get('size_bytes', 0)} bytes
SHA-256: {full_result.get('sha256', 'N/A')}
Engine: {full_result.get('engine', 'N/A')}
Rule Name: {full_result.get('rule_name', 'N/A') or 'N/A'}
Quarantine Path: {full_result.get('quarantine_path', 'N/A') or 'Not quarantined'}

Notes: {full_result.get('notes', 'N/A') if full_result.get('notes') else 'None'}
"""
        else:
            # Fallback to basic details
            details = f"""Scan Result Details:

Time: {values[0]}
Device: {values[1]}
Verdict: {values[2]}
File: {values[3]}
Size: {values[4]} bytes
Engine/Rule: {values[5]}
"""
        
        # Show in a scrollable dialog for better readability
        self._show_detailed_dialog("Scan Result Details", details)
    
    def _show_detailed_dialog(self, title: str, details: str):
        """Show detailed information in a scrollable dialog."""
        dialog = tk.Toplevel(self.frame)
        dialog.title(title)
        dialog.geometry("600x400")
        dialog.transient(self.main_window.root)  # Use root window instead of frame
        dialog.grab_set()
        
        # Create scrollable text area
        text_frame = ttk.Frame(dialog)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scrollbar = ttk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        text_area = tk.Text(text_frame, wrap=tk.WORD, yscrollcommand=scrollbar.set)
        text_area.pack(fill=tk.BOTH, expand=True)
        text_area.insert(tk.END, details)
        text_area.config(state=tk.DISABLED)  # Make read-only
        scrollbar.config(command=text_area.yview)
        
        # Close button
        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=5)
        ttk.Button(button_frame, text="Close", command=dialog.destroy).pack(side=tk.RIGHT)
        
        # Center the dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")
        
        dialog.focus_set()
    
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
        """Refresh sandbox data from database."""
        # Get the main window to access the database
        if hasattr(self.main_window, 'app') and self.main_window.app.database:
            # Load fresh scan results from database
            try:
                scan_results = self.main_window.app.database.get_scan_results(limit=100)
                self.load_results(scan_results)
                
                # Update summary cards
                self._update_summary_cards()
            except Exception as e:
                print(f"Error refreshing sandbox data: {e}")
        else:
            self._update_summary_cards()
            self._update_results_list()
    
    def _update_summary_cards(self):
        """Update summary cards with statistics from database."""
        # Get data from database
        scanned_count = 0
        infected_count = 0
        suspicious_count = 0
        quarantined_count = 0
        
        if hasattr(self.main_window, 'app') and self.main_window.app.database:
            try:
                summary = self.main_window.app.database.get_scan_summary()
                scanned_count = summary.get('total_scanned', 0)
                infected_count = summary.get('infected', 0)
                suspicious_count = summary.get('suspicious', 0)
                quarantined_count = summary.get('quarantined', 0)
            except Exception as e:
                print(f"Error fetching scan summary: {e}")
        
        self.scanned_count_label.config(text=str(scanned_count))
        self.infected_count_label.config(text=str(infected_count))
        self.suspicious_count_label.config(text=str(suspicious_count))
        self.quarantined_count_label.config(text=str(quarantined_count))
    
    def _update_results_list(self):
        """Update results list with scan results from database."""
        # Clear the tree
        self.tree.delete(*self.tree.get_children())
        
        # Get data from database
        if hasattr(self.main_window, 'app') and self.main_window.app.database:
            try:
                scan_results = self.main_window.app.database.get_scan_results(limit=100)
                self.load_results(scan_results)
            except Exception as e:
                print(f"Error fetching scan results: {e}")
                self.stats_label.config(text="Error loading scan results")
        else:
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
        # Check if we have database access
        if not (hasattr(self.main_window, 'app') and self.main_window.app.database):
            messagebox.showerror("Export Error", "Database not available")
            return
        
        # Ask user for export format
        from tkinter import simpledialog
        format_choice = simpledialog.askstring("Export Format", 
                                              "Enter export format (csv or json):", 
                                              initialvalue="csv")
        
        if not format_choice:
            return
            
        format_choice = format_choice.lower()
        if format_choice not in ['csv', 'json']:
            messagebox.showerror("Export Error", "Invalid format. Use 'csv' or 'json'")
            return
        
        # Ask user for file location
        from tkinter import filedialog
        file_ext = 'csv' if format_choice == 'csv' else 'json'
        filename = filedialog.asksaveasfilename(
            defaultextension=f".{file_ext}",
            filetypes=[(f"{format_choice.upper()} files", f"*.{file_ext}"), ("All files", "*.*")]
        )
        
        if not filename:
            return
        
        try:
            # Export data from database
            exported_data = self.main_window.app.database.export_scan_results(
                format_type=format_choice
            )
            
            # Write to file
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(exported_data)
            
            messagebox.showinfo("Export Success", f"Scan results exported to {filename}")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export scan results: {e}")
    
    def update_security_events(self, events: List[Dict]):
        """Update security events display."""
        # In a real implementation, this would update the security events display
        pass