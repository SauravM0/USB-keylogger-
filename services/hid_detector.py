"""
HID Injection Detector for "Rubber Ducky" defense.
Detects potential HID keyboard injection attacks by monitoring keystroke patterns.
"""

import time
import threading
from typing import Dict, List, Optional, Callable
from collections import deque
from dataclasses import dataclass

from storage import Database


@dataclass
class KeystrokeEvent:
    """Represents a single keystroke event."""
    timestamp: float
    key: str
    device_id: int


class HIDDetectionService:
    """Service for detecting HID injection attacks."""
    
    def __init__(self, database: Database):
        """
        Initialize HID detection service.
        
        Args:
            database: Database instance for storing security events
        """
        self.db = database
        self._monitoring = False
        self._stop_event = threading.Event()
        self._monitor_thread: Optional[threading.Thread] = None
        
        # Keystroke monitoring
        self.keystroke_buffer: Dict[int, deque] = {}  # device_id -> keystroke events
        self.keystroke_lock = threading.Lock()
        
        # Configuration
        self.burst_threshold = 30  # keys per second
        self.burst_duration = 1.0   # seconds
        self.min_burst_length = 50  # minimum keys in a burst
        
        # Known malicious VID/PID combinations (example values)
        self.denylist = {
            ("03eb", "6124"),  # Example Rubber Ducky VID/PID
            ("16c0", "0486"),  # Another example
        }
        
        # Alert callback
        self.on_alert: Optional[Callable[[Dict], None]] = None
    
    def start_monitoring(self, on_alert: Optional[Callable[[Dict], None]] = None) -> None:
        """
        Start monitoring for HID injection attacks.
        
        Args:
            on_alert: Callback function for alerts
        """
        if self._monitoring:
            return
        
        self.on_alert = on_alert
        self._monitoring = True
        self._stop_event.clear()
        
        self._monitor_thread = threading.Thread(target=self._monitor_worker, daemon=True)
        self._monitor_thread.start()
    
    def stop_monitoring(self) -> None:
        """Stop monitoring for HID injection attacks."""
        if not self._monitoring:
            return
        
        self._monitoring = False
        self._stop_event.set()
        
        if self._monitor_thread and self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=5)
    
    def is_monitoring(self) -> bool:
        """Check if monitoring is active."""
        return self._monitoring
    
    def add_keystroke(self, device_id: int, key: str) -> None:
        """
        Add a keystroke event for analysis.
        
        Args:
            device_id: USB device ID
            key: Key that was pressed
        """
        if not self._monitoring:
            return
        
        timestamp = time.time()
        
        with self.keystroke_lock:
            # Initialize buffer for this device if needed
            if device_id not in self.keystroke_buffer:
                self.keystroke_buffer[device_id] = deque(maxlen=1000)
            
            # Add keystroke event
            self.keystroke_buffer[device_id].append(KeystrokeEvent(timestamp, key, device_id))
    
    def check_device(self, device_id: int, vendor_id: Optional[str], product_id: Optional[str]) -> None:
        """
        Check a device for known malicious signatures.
        
        Args:
            device_id: USB device ID
            vendor_id: Vendor ID
            product_id: Product ID
        """
        # Check denylist
        if vendor_id and product_id:
            vid_pid = (vendor_id.lower(), product_id.lower())
            if vid_pid in self.denylist:
                self._trigger_alert(device_id, "denylist_match", {
                    "vendor_id": vendor_id,
                    "product_id": product_id,
                    "reason": "Device matches known malicious signature"
                })
    
    def _monitor_worker(self) -> None:
        """Background worker for continuous monitoring."""
        while not self._stop_event.is_set():
            try:
                self._analyze_keystrokes()
                time.sleep(0.1)  # Check every 100ms
            except Exception as e:
                print(f"Error in HID monitoring worker: {e}")
    
    def _analyze_keystrokes(self) -> None:
        """Analyze keystroke patterns for injection attacks."""
        current_time = time.time()
        
        with self.keystroke_lock:
            # Check each device's keystroke buffer
            for device_id, keystrokes in list(self.keystroke_buffer.items()):
                if len(keystrokes) < self.min_burst_length:
                    continue
                
                # Analyze recent keystrokes for burst patterns
                recent_keystrokes = [
                    ks for ks in keystrokes 
                    if current_time - ks.timestamp <= self.burst_duration
                ]
                
                if len(recent_keystrokes) >= self.burst_threshold * self.burst_duration:
                    # Potential burst detected
                    self._analyze_burst(device_id, recent_keystrokes)
    
    def _analyze_burst(self, device_id: int, keystrokes: List[KeystrokeEvent]) -> None:
        """
        Analyze a burst of keystrokes for injection patterns.
        
        Args:
            device_id: USB device ID
            keystrokes: List of recent keystrokes
        """
        if len(keystrokes) < self.min_burst_length:
            return
        
        # Calculate keystroke rate
        if len(keystrokes) >= 2:
            time_span = keystrokes[-1].timestamp - keystrokes[0].timestamp
            if time_span > 0:
                rate = len(keystrokes) / time_span
                
                # Check if rate exceeds threshold
                if rate >= self.burst_threshold:
                    self._trigger_alert(device_id, "keystroke_burst", {
                        "rate": rate,
                        "count": len(keystrokes),
                        "duration": time_span,
                        "threshold": self.burst_threshold
                    })
    
    def _trigger_alert(self, device_id: int, alert_type: str, details: Dict) -> None:
        """
        Trigger a security alert.
        
        Args:
            device_id: USB device ID
            alert_type: Type of alert
            details: Alert details
        """
        # Store in database
        event_id = self.db.add_security_event(
            event_type="hid_alert",
            device_id=device_id,
            details={
                "alert_type": alert_type,
                "details": details
            }
        )
        
        # Log to console
        print(f"🚨 HID Alert: {alert_type} on device {device_id}")
        
        # Call alert callback if registered
        if self.on_alert:
            try:
                self.on_alert({
                    "event_id": event_id,
                    "device_id": device_id,
                    "alert_type": alert_type,
                    "details": details,
                    "timestamp": time.time()
                })
            except Exception as e:
                print(f"Error in alert callback: {e}")
        
        # Optionally attempt auto-block if enabled
        # Note: This would require platform-specific implementation
        # and appropriate permissions
    
    def get_recent_alerts(self, limit: int = 50) -> List[Dict]:
        """
        Get recent HID security alerts.
        
        Args:
            limit: Maximum number of alerts to return
            
        Returns:
            List of security event dictionaries
        """
        return self.db.get_security_events(event_type="hid_alert", limit=limit)