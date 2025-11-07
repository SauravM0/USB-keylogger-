"""
Consent dialog shown on first launch.
Must be accepted before any capture can begin.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext


class ConsentDialog:
    """First-launch consent dialog."""
    
    def __init__(self, parent, consent_text: str):
        """
        Initialize consent dialog.
        
        Args:
            parent: Parent window
            consent_text: Full consent policy text
        """
        self.result = False
        
        # Create modal dialog
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Informed Consent Required")
        self.dialog.geometry("800x700")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Make dialog always visible and on top
        self.dialog.attributes('-topmost', True)  # Always on top
        self.dialog.lift()  # Bring to front
        self.dialog.focus_force()  # Force focus
        
        # Make dialog modal and centered
        self.dialog.protocol("WM_DELETE_WINDOW", self._on_decline)
        self._center_window()
        
        self._create_widgets(consent_text)
    
    def _center_window(self):
        """Center dialog on screen."""
        self.dialog.update_idletasks()
        width = self.dialog.winfo_width()
        height = self.dialog.winfo_height()
        x = (self.dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (height // 2)
        self.dialog.geometry(f'+{x}+{y}')
    
    def _create_widgets(self, consent_text):
        """Create dialog widgets."""
        # Title
        title_frame = tk.Frame(self.dialog, bg='#3498db', height=60)
        title_frame.pack(fill=tk.X)
        title_frame.pack_propagate(False)
        
        title_label = tk.Label(
            title_frame,
            text="📋 INFORMED CONSENT REQUIRED",
            font=('Segoe UI', 18, 'bold'),
            bg='#3498db',
            fg='white'
        )
        title_label.pack(pady=15)
        
        # Instructions
        instructions = tk.Label(
            self.dialog,
            text="Please read the following information carefully before proceeding.",
            font=('Segoe UI', 11),
            pady=10
        )
        instructions.pack()
        
        # Consent text (scrollable)
        text_frame = ttk.Frame(self.dialog)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        self.text_widget = scrolledtext.ScrolledText(
            text_frame,
            wrap=tk.WORD,
            font=('Segoe UI', 10),
            padx=15,
            pady=15
        )
        self.text_widget.pack(fill=tk.BOTH, expand=True)
        self.text_widget.insert(1.0, consent_text)
        self.text_widget.config(state=tk.DISABLED)
        
        # Checkbox
        checkbox_frame = ttk.Frame(self.dialog)
        checkbox_frame.pack(pady=10)
        
        self.agree_var = tk.BooleanVar(value=False)
        checkbox = ttk.Checkbutton(
            checkbox_frame,
            text="I have read and understood the above information",
            variable=self.agree_var,
            command=self._on_checkbox_change
        )
        checkbox.pack()
        
        # Buttons
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(pady=20)
        
        self.accept_btn = ttk.Button(
            button_frame,
            text="✓ I Consent",
            command=self._on_accept,
            width=20,
            state=tk.DISABLED
        )
        self.accept_btn.grid(row=0, column=0, padx=10)
        
        decline_btn = ttk.Button(
            button_frame,
            text="✗ I Decline",
            command=self._on_decline,
            width=20
        )
        decline_btn.grid(row=0, column=1, padx=10)
        
        # Warning label
        warning = tk.Label(
            self.dialog,
            text="⚠️ You must consent to use this application",
            font=('Segoe UI', 9, 'italic'),
            fg='#e74c3c'
        )
        warning.pack()
    
    def _on_checkbox_change(self):
        """Enable/disable accept button based on checkbox."""
        if self.agree_var.get():
            self.accept_btn.config(state=tk.NORMAL)
        else:
            self.accept_btn.config(state=tk.DISABLED)
    
    def _on_accept(self):
        """Handle consent acceptance."""
        self.result = True
        self.dialog.destroy()
    
    def _on_decline(self):
        """Handle consent decline."""
        self.result = False
        self.dialog.destroy()
    
    def show(self) -> bool:
        """
        Show consent dialog and wait for response.
        
        Returns:
            True if consent was given, False otherwise
        """
        # Force the dialog to be visible (Windows fix)
        self.dialog.update()
        self.dialog.deiconify()
        self.dialog.lift()
        self.dialog.attributes('-topmost', True)
        self.dialog.focus_force()
        
        # Flash the window to get user attention
        try:
            self.dialog.attributes('-alpha', 0.0)
            self.dialog.update()
            self.dialog.attributes('-alpha', 1.0)
            self.dialog.update()
        except:
            pass
        
        self.dialog.wait_window()
        return self.result
