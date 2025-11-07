"""
Monitoring coordinator for managing session and device providers.
Coordinates event collection and storage across all monitoring sources.
"""

import sys
import os
from typing import Optional, Callable, Dict
from datetime import datetime

from providers import get_session_provider, get_device_provider
from providers.base import SystemEvent, DeviceEvent
from storage import Database

# Import new services
from services.scanner import ScannerService
from services.hid_detector import HIDDetectionService


class MonitoringCoordinator:
    """
    Coordinates system session and device monitoring.
    Manages providers and routes events to database storage.
    """
    
    def __init__(self, database: Database):
        """
        Initialize monitoring coordinator.
        
        Args:
            database: Database instance for event storage
        """
        self.database = database
        self.session_provider = get_session_provider()
        self.device_provider = get_device_provider()
        self._monitoring_active = False
        
        # Initialize new services
        self.scanner_service = ScannerService(database)
        self.hid_detector = HIDDetectionService(database)
        
        # Callbacks for UI updates
        self._on_session_event: Optional[Callable[[SystemEvent], None]] = None
        self._on_device_event: Optional[Callable[[DeviceEvent], None]] = None
        self._on_security_alert: Optional[Callable[[Dict], None]] = None
        
        # Get capabilities
        self.session_capabilities = {}
        self.device_capabilities = {}
        
        if self.session_provider:
            self.session_capabilities = self.session_provider.get_capabilities()
        
        if self.device_provider:
            self.device_capabilities = self.device_provider.get_capabilities()
    
    def start_monitoring(self) -> bool:
        """
        Start monitoring system sessions and devices.
        
        Returns:
            True if monitoring started successfully
        """
        if self._monitoring_active:
            return True
        
        success = True
        
        # Start session monitoring
        if self.session_provider:
            try:
                if self.session_provider.start(self._handle_session_event):
                    print("✓ Session monitoring started")
                    self.database.add_audit_log(
                        action="start_session_monitoring",
                        actor="system",
                        details={"capabilities": self.session_capabilities}
                    )
                else:
                    print("✗ Failed to start session monitoring")
                    success = False
            except Exception as e:
                print(f"ERROR: Failed to start session monitoring: {e}")
                success = False
        else:
            print("⚠ Session monitoring not available on this platform")
        
        # Start device monitoring
        if self.device_provider:
            try:
                if self.device_provider.start(self._handle_device_event):
                    print("✓ Device monitoring started")
                    self.database.add_audit_log(
                        action="start_device_monitoring",
                        actor="system",
                        details={"capabilities": self.device_capabilities}
                    )
                else:
                    print("✗ Failed to start device monitoring")
                    success = False
            except Exception as e:
                print(f"ERROR: Failed to start device monitoring: {e}")
                success = False
        else:
            print("⚠ Device monitoring not available on this platform")
        
        # Start HID detection monitoring
        try:
            self.hid_detector.start_monitoring(on_alert=self._handle_security_alert)
            print("✓ HID injection detection started")
        except Exception as e:
            print(f"ERROR: Failed to start HID detection: {e}")
        
        if success:
            self._monitoring_active = True
        
        return success
    
    def stop_monitoring(self) -> None:
        """Stop all monitoring."""
        if not self._monitoring_active:
            return
        
        # Stop session monitoring
        if self.session_provider and self.session_provider.is_running():
            try:
                self.session_provider.stop()
                print("✓ Session monitoring stopped")
                self.database.add_audit_log(
                    action="stop_session_monitoring",
                    actor="system"
                )
            except Exception as e:
                print(f"ERROR: Failed to stop session monitoring: {e}")
        
        # Stop device monitoring
        if self.device_provider and self.device_provider.is_running():
            try:
                self.device_provider.stop()
                print("✓ Device monitoring stopped")
                self.database.add_audit_log(
                    action="stop_device_monitoring",
                    actor="system"
                )
            except Exception as e:
                print(f"ERROR: Failed to stop device monitoring: {e}")
        
        # Stop HID detection monitoring
        try:
            self.hid_detector.stop_monitoring()
            print("✓ HID injection detection stopped")
        except Exception as e:
            print(f"ERROR: Failed to stop HID detection: {e}")
        
        # Stop scanner service
        try:
            self.scanner_service.stop_scanning()
            print("✓ Malware scanning service stopped")
        except Exception as e:
            print(f"ERROR: Failed to stop scanning service: {e}")
        
        self._monitoring_active = False
    
    def is_monitoring_active(self) -> bool:
        """Check if monitoring is currently active."""
        return self._monitoring_active
    
    def _handle_session_event(self, event: SystemEvent) -> None:
        """
        Handle a system session event from provider.
        
        Args:
            event: SystemEvent object
        """
        try:
            # Store in database
            self.database.add_system_session_event(
                user=event.user,
                event_type=event.event_type.value,
                source=event.session_source.value,
                host=event.remote_host,
                session_id_external=event.session_id,
                raw_metadata=event.raw_metadata
            )
            
            # Notify UI callback if registered
            if self._on_session_event:
                self._on_session_event(event)
            
            print(f"📝 Session event: {event.event_type.value} - {event.user} ({event.session_source.value})")
        
        except Exception as e:
            print(f"ERROR: Failed to handle session event: {e}")
            import traceback
            traceback.print_exc()
    
    def _handle_device_event(self, event: DeviceEvent) -> None:
        """
        Handle a device event from provider.
        
        Args:
            event: DeviceEvent object
        """
        try:
            # Add or update device in database
            device_id = self.database.add_or_update_device(
                bus=event.bus.value,
                vendor_id=event.vendor_id,
                product_id=event.product_id,
                serial=event.serial,
                name=event.device_name,
                device_class=event.device_class,
                device_subclass=event.device_subclass
            )
            
            # Store event
            self.database.add_device_event(
                device_id=device_id,
                event_type=event.event_type.value,
                mount_point=event.mount_point,
                fs_type=event.fs_type,
                raw_metadata=event.raw_metadata
            )
            
            # Check for USB device mount events to trigger scanning
            if event.event_type.value == 'mount' and event.bus.value == 'usb' and event.mount_point:
                try:
                    self.scanner_service.start_scan_on_mount(device_id, event.mount_point)
                    # Also add the mount point to USB monitor for file event monitoring
                    if self.device_provider and hasattr(self.device_provider, '_usb_monitor'):
                        usb_monitor = getattr(self.device_provider, '_usb_monitor', None)
                        if usb_monitor:
                            usb_monitor.add_usb_mount_point(event.mount_point)
                except Exception as scan_error:
                    print(f"ERROR: Failed to start scan on mount: {scan_error}")
            
            # Check HID devices for malicious signatures
            if event.bus.value == 'usb':
                self.hid_detector.check_device(device_id, event.vendor_id, event.product_id)
            
            # Notify UI callback if registered
            if self._on_device_event:
                self._on_device_event(event)
            
            print(f"🔌 Device event: {event.event_type.value} - {event.device_name} ({event.bus.value})")
        
        except Exception as e:
            print(f"ERROR: Failed to handle device event: {e}")
            import traceback
            traceback.print_exc()
    
    def _handle_usb_file_event(self, event_data: Dict) -> None:
        """
        Handle USB file events from the file monitor.
        
        Args:
            event_data: File event data dictionary
        """
        try:
            # Extract event information
            timestamp = event_data.get('timestamp', datetime.now().isoformat())
            operation = event_data.get('op', 'unknown')
            file_path = event_data.get('path', '')
            filename = event_data.get('filename', os.path.basename(file_path) if file_path else '')
            size_bytes = event_data.get('size_bytes', 0)
            process = event_data.get('process', 'Unknown')
            user = event_data.get('user', 'Unknown')
            
            # For now, we'll log this event
            # In a real implementation, we would correlate this with device information
            print(f"📁 USB File Event: {operation} {filename} ({size_bytes} bytes)")
            
            # This is a simplified implementation - in a real system, we would:
            # 1. Correlate the file event with the correct USB device
            # 2. Store the event in the usb_file_events table
            # 3. Update UI components
            
        except Exception as e:
            print(f"ERROR: Failed to handle USB file event: {e}")
            import traceback
            traceback.print_exc()
    
    def _handle_security_alert(self, alert_data: Dict) -> None:
        """
        Handle a security alert from HID detection service.
        
        Args:
            alert_data: Alert data dictionary
        """
        try:
            # Notify UI callback if registered
            if self._on_security_alert:
                self._on_security_alert(alert_data)
            
            print(f"🚨 Security alert: {alert_data}")
        
        except Exception as e:
            print(f"ERROR: Failed to handle security alert: {e}")
    
    def set_session_event_callback(self, callback: Callable[[SystemEvent], None]) -> None:
        """
        Set callback for session events (for UI updates).
        
        Args:
            callback: Function to call when session event occurs
        """
        self._on_session_event = callback
    
    def set_device_event_callback(self, callback: Callable[[DeviceEvent], None]) -> None:
        """
        Set callback for device events (for UI updates).
        
        Args:
            callback: Function to call when device event occurs
        """
        self._on_device_event = callback
    
    def set_security_alert_callback(self, callback: Callable[[Dict], None]) -> None:
        """
        Set callback for security alerts (for UI updates).
        
        Args:
            callback: Function to call when security alert occurs
        """
        self._on_security_alert = callback
    
    def get_current_sessions(self):
        """Get currently active system sessions."""
        if self.session_provider:
            return self.session_provider.get_current_sessions()
        return []
    
    def get_connected_devices(self):
        """Get currently connected devices."""
        if self.device_provider:
            return self.device_provider.get_connected_devices()
        return []
    
    def get_capabilities(self) -> dict:
        """
        Get monitoring capabilities for current platform.
        
        Returns:
            Dictionary with session and device capabilities
        """
        return {
            'platform': sys.platform,
            'session_monitoring': self.session_capabilities,
            'device_monitoring': self.device_capabilities,
        }