#!/usr/bin/env python3
"""
Keystroke Analyzer - Ethical Recording Application
Main entry point that coordinates all components.
"""

import sys
import os
from datetime import datetime
from typing import Optional
import tkinter as tk
from tkinter import messagebox

# Import modules
from security import ConsentManager, EncryptionManager
from storage import Database
from capture import KeystrokeCapture, ClipboardCapture
from analytics import KeystrokeAnalyzer
from monitoring import MonitoringCoordinator
from ui import MainWindow
from ui.consent_dialog import ConsentDialog
from api import USBAPIServer

# Import new services
from services.scanner import ScannerService
from services.hid_detector import HIDDetectionService


class KeystrokeAnalyzerApp:
    """Main application controller."""
    
    def __init__(self):
        """Initialize the application."""
        # Core components
        self.consent_manager = ConsentManager()
        self.config = self.consent_manager.load_config()
        self.database: Optional[Database] = None
        self.encryption: Optional[EncryptionManager] = None
        self.keystroke_capture: Optional[KeystrokeCapture] = None
        self.clipboard_capture: Optional[ClipboardCapture] = None
        self.analyzer = KeystrokeAnalyzer()
        self.monitoring_coordinator: Optional[MonitoringCoordinator] = None
        self.api_server: Optional[USBAPIServer] = None
        self.main_window: Optional[MainWindow] = None
        
        # New services
        self.scanner_service: Optional[ScannerService] = None
        self.hid_detector: Optional[HIDDetectionService] = None
        
        # State
        self.current_session_id: Optional[int] = None
        self.keystroke_count = 0
        self.monitoring_active = False
    
    def check_consent(self) -> bool:
        """
        Check if user has given consent, or request it.
        
        Returns:
            True if consent is given, False otherwise
        """
        if self.consent_manager.has_consent():
            return True
        
        # Show consent dialog
        try:
            root = tk.Tk()
            root.withdraw()  # Hide main window during consent
            
            consent_text = ConsentManager.get_consent_text()
            dialog = ConsentDialog(root, consent_text)
            result = dialog.show()
            
            if result:
                self.consent_manager.grant_consent()
                root.destroy()
                return True
            else:
                root.destroy()
                messagebox.showinfo(
                    "Consent Required",
                    "You must consent to data capture to use this application.\n"
                    "The application will now exit."
                )
                return False
        except Exception as e:
            print(f"ERROR: Failed to show consent dialog: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def initialize_components(self) -> bool:
        """
        Initialize all application components.
        
        Returns:
            True if successful
        """
        try:
            # Initialize database
            self.database = Database("keystroke_data.db")
            
            # Initialize encryption if enabled
            if self.config.get('encryption_enabled', True):
                # For demo, use a default passphrase
                # In production, this should be requested from user
                self.encryption = EncryptionManager()
                passphrase = self.config.get('passphrase', 'default_secure_passphrase_change_me')
                self.encryption.set_passphrase(passphrase)
                
                # Store salt in database metadata
                salt_b64 = self.encryption.get_salt_b64()
                self.database.set_metadata('encryption_salt', salt_b64)
            
            # Initialize keystroke capture
            self.keystroke_capture = KeystrokeCapture(
                on_keystroke=self._on_keystroke_event
            )
            
            # Initialize clipboard capture if enabled
            if self.config.get('clipboard_capture', False):
                self.clipboard_capture = ClipboardCapture(
                    on_clipboard_change=self._on_clipboard_event
                )
            
            # Load excluded apps
            excluded_apps = self.config.get('excluded_apps', [])
            for app in excluded_apps:
                self.keystroke_capture.add_excluded_app(app)
            
            # Initialize monitoring coordinator
            self.monitoring_coordinator = MonitoringCoordinator(self.database)
            
            # Initialize new services
            self.scanner_service = ScannerService(self.database)
            self.hid_detector = HIDDetectionService(self.database)
            
            # Set up callbacks for security alerts
            if self.monitoring_coordinator:
                self.monitoring_coordinator.set_security_alert_callback(self._on_security_alert)
            
            # Initialize API server
            try:
                self.api_server = USBAPIServer(self.database, host='localhost', port=8080)
                # Start API server in background thread
                import threading
                api_thread = threading.Thread(target=self.api_server.start, daemon=True)
                api_thread.start()
                print("✓ USB API server started on http://localhost:8080")
            except Exception as e:
                print(f"⚠ Failed to start USB API server: {e}")
                self.api_server = None
            
            return True
        
        except Exception as e:
            messagebox.showerror(
                "Initialization Error",
                f"Failed to initialize application:\n{str(e)}"
            )
            return False
    
    def _on_keystroke_event(self, key: str, timestamp: datetime, 
                           app_name: str, window_title: str) -> None:
        """Handle keystroke event from capture module."""
        if not self.current_session_id or not self.database:
            return
        
        try:
            # Encrypt key if encryption is enabled
            is_encrypted = False
            stored_key = key
            
            if self.encryption and self.encryption.is_configured():
                try:
                    stored_key = self.encryption.encrypt_to_b64(key)
                    is_encrypted = True
                except Exception:
                    # If encryption fails, store redacted
                    stored_key = "<ENCRYPTION_ERROR>"
            
            # Store in database
            self.database.add_keystroke(
                session_id=self.current_session_id,
                key=stored_key,
                app_name=app_name,
                window_title=window_title,
                is_encrypted=is_encrypted
            )
            
            # Update UI stats
            self.keystroke_count += 1
            if self.main_window:
                self.main_window.update_stats(self.keystroke_count, app_name)
        
        except Exception as e:
            print(f"Error handling keystroke: {e}")
    
    def _on_clipboard_event(self, content: str, timestamp: datetime) -> None:
        """Handle clipboard event from capture module."""
        if not self.current_session_id or not self.database:
            return
        
        try:
            # Encrypt content if encryption is enabled
            is_encrypted = False
            stored_content = content
            
            if self.encryption and self.encryption.is_configured():
                try:
                    stored_content = self.encryption.encrypt_to_b64(content)
                    is_encrypted = True
                except Exception:
                    stored_content = "<ENCRYPTION_ERROR>"
            
            # Store in database
            self.database.add_clipboard_event(
                session_id=self.current_session_id,
                content=stored_content,
                is_encrypted=is_encrypted
            )
        
        except Exception as e:
            print(f"Error handling clipboard: {e}")
    
    def _on_security_alert(self, alert_data: dict) -> None:
        """
        Handle security alert from HID detection service.
        
        Args:
            alert_data: Alert data dictionary
        """
        try:
            # In a real implementation, this would trigger UI notifications
            # For now, we'll just log the alert
            print(f"🚨 Security Alert: {alert_data}")
            
            # Show a toast notification in the UI if possible
            if self.main_window:
                # This would trigger a visual alert in the UI
                pass
        
        except Exception as e:
            print(f"Error handling security alert: {e}")
    
    def start_capture(self) -> bool:
        """
        Start keystroke capture and system monitoring.
        
        Returns:
            True if started successfully
        """
        if not self.database:
            return False
        
        try:
            # Create new session
            self.current_session_id = self.database.create_session(
                notes="Recording session"
            )
            self.keystroke_count = 0
            
            # Start keystroke capture
            if self.keystroke_capture:
                success = self.keystroke_capture.start()
                if not success:
                    return False
            
            if self.clipboard_capture:
                self.clipboard_capture.start()
            
            # Start system and device monitoring
            if self.monitoring_coordinator:
                if self.monitoring_coordinator.start_monitoring():
                    self.monitoring_active = True
                    print("✓ System and device monitoring started")
                else:
                    print("⚠ System monitoring failed to start (may require admin privileges)")
            
            return True
        
        except Exception as e:
            messagebox.showerror("Start Error", f"Failed to start capture:\n{str(e)}")
            return False
    
    def pause_capture(self) -> None:
        """Pause keystroke capture."""
        if self.keystroke_capture:
            self.keystroke_capture.pause()
    
    def resume_capture(self) -> None:
        """Resume keystroke capture."""
        if self.keystroke_capture:
            self.keystroke_capture.resume()
    
    def stop_capture(self) -> None:
        """Stop keystroke capture and system monitoring."""
        if self.keystroke_capture:
            self.keystroke_capture.stop()
        
        if self.clipboard_capture:
            self.clipboard_capture.stop()
        
        # Stop system and device monitoring
        if self.monitoring_coordinator and self.monitoring_active:
            self.monitoring_coordinator.stop_monitoring()
            self.monitoring_active = False
            print("✓ System and device monitoring stopped")
        
        if self.database and self.current_session_id:
            self.database.end_session(self.current_session_id)
            self.current_session_id = None
    
    def panic_delete(self) -> bool:
        """
        Perform panic delete of all data.
        
        Returns:
            True if successful
        """
        # Stop capture first
        self.stop_capture()
        
        # Delete database
        if self.database:
            success = self.database.panic_delete()
            if success:
                # Reinitialize database
                self.database = Database("keystroke_data.db")
                return True
        
        return False
    
    def run(self) -> None:
        """Run the application."""
        # Check consent first
        if not self.check_consent():
            sys.exit(0)
        
        # Initialize components
        if not self.initialize_components():
            sys.exit(1)
        
        # Create main window
        try:
            self.main_window = MainWindow(
                on_start_capture=self.start_capture,
                on_pause_capture=self.pause_capture,
                on_stop_capture=self.stop_capture,
                on_panic_delete=self.panic_delete
            )
        except Exception as e:
            print(f"ERROR: Failed to create main window: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
        
        # Connect tabs to database
        try:
            if self.database:
                # Load sessions
                sessions = self.database.get_all_sessions(limit=50)
                self.main_window.sessions.load_sessions(sessions)
                
                # Load timeline events
                timeline_events = self.database.get_timeline_events(limit=100)
                self.main_window.timeline.load_events(timeline_events)
                
                # Load devices
                devices = self.database.get_all_devices()
                self.main_window.devices.load_devices(devices)
                
                # Load USB activity
                # Try to load new USB file events first, fallback to old transfers
                try:
                    usb_events = self.database.get_usb_file_events(limit=100)
                    self.main_window.usb_activity.load_events(usb_events)
                except Exception:
                    # Fallback to old method
                    usb_transfers = self.database.get_usb_data_transfers(limit=100)
                    self.main_window.usb_activity.load_events(usb_transfers)
                
                # Load sandbox data (scan results)
                try:
                    scan_results = self.database.get_scan_results(limit=100)
                    self.main_window.sandbox.load_results(scan_results)
                except Exception as e:
                    print(f"Warning: Could not load scan results: {e}")
                    # Try to load security events as fallback
                    try:
                        security_events = self.database.get_security_events(limit=50)
                        self.main_window.sandbox.update_security_events(security_events)
                    except Exception as e2:
                        print(f"Warning: Could not load security events: {e2}")
        except Exception as e:
            print(f"ERROR: Failed to load data: {e}")
            import traceback
            traceback.print_exc()
        
        # Run main loop
        self.main_window.run()
        
        # Cleanup on exit
        self.cleanup()
    
    def cleanup(self) -> None:
        """Cleanup resources on exit."""
        # Stop capture if active
        if self.keystroke_capture and self.keystroke_capture.is_capturing:
            self.stop_capture()
        
        # Stop API server
        if self.api_server:
            try:
                self.api_server.stop()
            except Exception:
                pass  # Ignore errors during shutdown
        
        # Close database
        if self.database:
            self.database.close()
        
        # Clear encryption keys from memory
        if self.encryption:
            self.encryption.clear()


def main():
    """Main entry point."""
    print("=" * 70)
    print("SYSTEM ACTIVITY MONITOR - Consent-First Recording Application")
    print("Version 2.0.0")
    print("=" * 70)
    print()
    print("IMPORTANT ETHICAL NOTICE:")
    print("• This app NEVER runs hidden or in stealth mode")
    print("• Visible 'MONITORING ACTIVE' indicator always shown when running")
    print("• Monitors: System logins, device connections, optional keystrokes")
    print("• Password fields are automatically redacted")
    print("• No automatic startup - requires explicit consent")
    print("• You have full control over your data")
    print()
    print("Starting application...")
    print()
    
    try:
        app = KeystrokeAnalyzerApp()
        app.run()
    except KeyboardInterrupt:
        print("\nApplication interrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\nFATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()