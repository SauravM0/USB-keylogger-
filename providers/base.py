"""
Base provider interfaces for session and device monitoring.
Defines abstract interfaces that OS-specific implementations must follow.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Callable, Dict, List
from enum import Enum


class EventType(Enum):
    """Types of system events."""
    LOGIN = "login"
    LOGOUT = "logout"
    LOCK = "lock"
    UNLOCK = "unlock"
    SWITCH = "switch"  # Fast user switch


class SessionSource(Enum):
    """Sources/types of system sessions."""
    CONSOLE = "console"
    RDP = "rdp"
    SSH = "ssh"
    TTY = "tty"
    OTHER = "other"


class DeviceEventType(Enum):
    """Types of device events."""
    ATTACH = "attach"
    DETACH = "detach"
    MOUNT = "mount"
    UNMOUNT = "unmount"


class DeviceBus(Enum):
    """Device bus/connection types."""
    USB = "usb"
    BLUETOOTH = "bluetooth"
    DISPLAY = "display"
    OTHER = "other"


@dataclass
class SystemEvent:
    """Represents a system session event (login, logout, lock, unlock)."""
    timestamp: datetime
    event_type: EventType
    user: str
    session_source: SessionSource = SessionSource.CONSOLE
    remote_host: Optional[str] = None
    session_id: Optional[str] = None
    lock_state: Optional[str] = None
    raw_metadata: Dict = field(default_factory=dict)


@dataclass
class DeviceEvent:
    """Represents a device connection/disconnection event."""
    timestamp: datetime
    event_type: DeviceEventType
    bus: DeviceBus
    vendor_id: Optional[str] = None
    product_id: Optional[str] = None
    serial: Optional[str] = None
    device_name: str = "Unknown Device"
    device_class: Optional[str] = None
    device_subclass: Optional[str] = None
    mount_point: Optional[str] = None
    fs_type: Optional[str] = None
    capacity: Optional[int] = None
    raw_metadata: Dict = field(default_factory=dict)


class SessionProvider(ABC):
    """
    Abstract base class for system session monitoring.
    OS-specific implementations must inherit from this.
    """
    
    def __init__(self):
        """Initialize the session provider."""
        self._callback: Optional[Callable[[SystemEvent], None]] = None
        self._running = False
    
    @abstractmethod
    def start(self, callback: Callable[[SystemEvent], None]) -> bool:
        """
        Start monitoring system session events.
        
        Args:
            callback: Function to call when event is detected
            
        Returns:
            True if started successfully
        """
        pass
    
    @abstractmethod
    def stop(self) -> None:
        """Stop monitoring system session events."""
        pass
    
    @abstractmethod
    def get_current_sessions(self) -> List[Dict]:
        """
        Get list of currently active sessions.
        
        Returns:
            List of session dictionaries with user, source, etc.
        """
        pass
    
    @abstractmethod
    def get_capabilities(self) -> Dict[str, bool]:
        """
        Get capabilities of this provider on current OS.
        
        Returns:
            Dictionary of feature names to availability
        """
        pass
    
    def is_running(self) -> bool:
        """Check if monitoring is active."""
        return self._running


class DeviceProvider(ABC):
    """
    Abstract base class for device monitoring.
    OS-specific implementations must inherit from this.
    """
    
    def __init__(self):
        """Initialize the device provider."""
        self._callback: Optional[Callable[[DeviceEvent], None]] = None
        self._running = False
    
    @abstractmethod
    def start(self, callback: Callable[[DeviceEvent], None]) -> bool:
        """
        Start monitoring device connection events.
        
        Args:
            callback: Function to call when event is detected
            
        Returns:
            True if started successfully
        """
        pass
    
    @abstractmethod
    def stop(self) -> None:
        """Stop monitoring device connection events."""
        pass
    
    @abstractmethod
    def get_connected_devices(self) -> List[Dict]:
        """
        Get list of currently connected devices.
        
        Returns:
            List of device dictionaries
        """
        pass
    
    @abstractmethod
    def get_capabilities(self) -> Dict[str, bool]:
        """
        Get capabilities of this provider on current OS.
        
        Returns:
            Dictionary of feature names to availability
        """
        pass
    
    def is_running(self) -> bool:
        """Check if monitoring is active."""
        return self._running
