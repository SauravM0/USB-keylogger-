"""
Provider factory for creating OS-specific session and device providers.
"""

import sys
from typing import Optional

from .base import SessionProvider, DeviceProvider


def get_session_provider() -> Optional[SessionProvider]:
    """
    Get the appropriate session provider for the current OS.
    
    Returns:
        SessionProvider instance or None if not supported
    """
    if sys.platform == 'win32':
        from .windows_provider import WindowsSessionProvider
        return WindowsSessionProvider()
    elif sys.platform == 'linux':
        from .linux_provider import LinuxSessionProvider
        return LinuxSessionProvider()
    elif sys.platform == 'darwin':
        from .mac_provider import MacSessionProvider
        return MacSessionProvider()
    else:
        print(f"WARNING: Session monitoring not supported on platform: {sys.platform}")
        return None


def get_device_provider() -> Optional[DeviceProvider]:
    """
    Get the appropriate device provider for the current OS.
    
    Returns:
        DeviceProvider instance or None if not supported
    """
    if sys.platform == 'win32':
        from .windows_provider import WindowsDeviceProvider
        return WindowsDeviceProvider()
    elif sys.platform == 'linux':
        from .linux_provider import LinuxDeviceProvider
        return LinuxDeviceProvider()
    elif sys.platform == 'darwin':
        from .mac_provider import MacDeviceProvider
        return MacDeviceProvider()
    else:
        print(f"WARNING: Device monitoring not supported on platform: {sys.platform}")
        return None
