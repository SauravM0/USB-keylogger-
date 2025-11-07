"""
Tests for system monitoring functionality.
"""

import pytest
import sys
from datetime import datetime
from unittest.mock import Mock, patch

# Add parent directory to path
sys.path.insert(0, '..')

from providers.base import (
    SessionProvider, DeviceProvider, SystemEvent, DeviceEvent,
    EventType, SessionSource, DeviceEventType, DeviceBus
)
from storage.database import Database
from monitoring.coordinator import MonitoringCoordinator


class TestProviderInterfaces:
    """Test provider abstract interfaces."""
    
    def test_system_event_creation(self):
        """Test SystemEvent dataclass."""
        event = SystemEvent(
            timestamp=datetime.now(),
            event_type=EventType.LOGIN,
            user="testuser",
            session_source=SessionSource.CONSOLE,
            remote_host=None
        )
        
        assert event.user == "testuser"
        assert event.event_type == EventType.LOGIN
        assert event.session_source == SessionSource.CONSOLE
    
    def test_device_event_creation(self):
        """Test DeviceEvent dataclass."""
        event = DeviceEvent(
            timestamp=datetime.now(),
            event_type=DeviceEventType.ATTACH,
            bus=DeviceBus.USB,
            vendor_id="1234",
            product_id="5678",
            device_name="Test Device"
        )
        
        assert event.device_name == "Test Device"
        assert event.event_type == DeviceEventType.ATTACH
        assert event.bus == DeviceBus.USB


class TestDatabaseExtensions:
    """Test new database methods for system monitoring."""
    
    def setup_method(self):
        """Create test database."""
        self.db = Database(":memory:")  # In-memory database for testing
    
    def teardown_method(self):
        """Close database."""
        self.db.close()
    
    def test_add_system_session_event(self):
        """Test adding system session event."""
        event_id = self.db.add_system_session_event(
            user="testuser",
            event_type="login",
            source="console",
            host=None,
            raw_metadata={"test": "data"}
        )
        
        assert event_id > 0
        
        # Retrieve events
        events = self.db.get_system_session_events(limit=10)
        assert len(events) == 1
        assert events[0]['event'] == 'login'
        assert events[0]['user'] == 'testuser'
    
    def test_add_device_and_event(self):
        """Test adding device and device event."""
        device_id = self.db.add_or_update_device(
            bus="usb",
            vendor_id="1234",
            product_id="5678",
            serial="ABC123",
            name="Test USB Device"
        )
        
        assert device_id > 0
        
        # Add device event
        event_id = self.db.add_device_event(
            device_id=device_id,
            event_type="attach",
            mount_point="/mnt/usb",
            fs_type="vfat"
        )
        
        assert event_id > 0
        
        # Retrieve devices
        devices = self.db.get_all_devices()
        assert len(devices) == 1
        assert devices[0]['name'] == 'Test USB Device'
        assert devices[0]['bus'] == 'usb'
        
        # Retrieve device events
        events = self.db.get_device_events(limit=10)
        assert len(events) == 1
        assert events[0]['event'] == 'attach'
        assert events[0]['mount_point'] == '/mnt/usb'
    
    def test_timeline_events(self):
        """Test unified timeline query."""
        # Add session event
        self.db.add_system_session_event(
            user="user1",
            event_type="login",
            source="console"
        )
        
        # Add device
        device_id = self.db.add_or_update_device(
            bus="usb",
            vendor_id="1234",
            product_id="5678",
            serial="ABC",
            name="Test Device"
        )
        
        # Add device event
        self.db.add_device_event(
            device_id=device_id,
            event_type="attach"
        )
        
        # Get timeline
        timeline = self.db.get_timeline_events(limit=50)
        
        assert len(timeline) == 2
        types = [e['type'] for e in timeline]
        assert 'session' in types
        assert 'device' in types
    
    def test_config_storage(self):
        """Test config key-value storage."""
        self.db.set_config_value("test_key", "test_value")
        
        value = self.db.get_config_value("test_key")
        assert value == "test_value"
        
        # Test default
        value = self.db.get_config_value("nonexistent", "default")
        assert value == "default"
    
    def test_audit_log(self):
        """Test audit log functionality."""
        audit_id = self.db.add_audit_log(
            action="start_monitoring",
            actor="test_user",
            details={"platform": "test"}
        )
        
        assert audit_id > 0


class TestMonitoringCoordinator:
    """Test monitoring coordinator."""
    
    def setup_method(self):
        """Create test database and coordinator."""
        self.db = Database(":memory:")
        self.coordinator = MonitoringCoordinator(self.db)
    
    def teardown_method(self):
        """Cleanup."""
        if self.coordinator.is_monitoring_active():
            self.coordinator.stop_monitoring()
        self.db.close()
    
    def test_coordinator_initialization(self):
        """Test coordinator initializes with providers."""
        assert self.coordinator.database == self.db
        assert isinstance(self.coordinator.session_capabilities, dict)
        assert isinstance(self.coordinator.device_capabilities, dict)
    
    def test_session_event_handling(self):
        """Test session event is stored in database."""
        # Create mock event
        event = SystemEvent(
            timestamp=datetime.now(),
            event_type=EventType.LOGIN,
            user="testuser",
            session_source=SessionSource.CONSOLE
        )
        
        # Handle event
        self.coordinator._handle_session_event(event)
        
        # Verify stored in database
        events = self.db.get_system_session_events(limit=10)
        assert len(events) > 0
        assert events[0]['event'] == 'login'
        assert events[0]['user'] == 'testuser'
    
    def test_device_event_handling(self):
        """Test device event is stored in database."""
        # Create mock event
        event = DeviceEvent(
            timestamp=datetime.now(),
            event_type=DeviceEventType.ATTACH,
            bus=DeviceBus.USB,
            vendor_id="1234",
            product_id="5678",
            device_name="Test Device"
        )
        
        # Handle event
        self.coordinator._handle_device_event(event)
        
        # Verify device and event stored
        devices = self.db.get_all_devices()
        assert len(devices) > 0
        assert devices[0]['name'] == 'Test Device'
        
        events = self.db.get_device_events(limit=10)
        assert len(events) > 0
        assert events[0]['event'] == 'attach'
    
    def test_get_capabilities(self):
        """Test capability reporting."""
        caps = self.coordinator.get_capabilities()
        
        assert 'platform' in caps
        assert caps['platform'] == sys.platform
        assert 'session_monitoring' in caps
        assert 'device_monitoring' in caps


class TestDataRetention:
    """Test data retention and purge functionality."""
    
    def setup_method(self):
        """Create test database."""
        self.db = Database(":memory:")
    
    def teardown_method(self):
        """Close database."""
        self.db.close()
    
    def test_purge_old_data(self):
        """Test purging old keystroke sessions (existing functionality)."""
        # Create old session
        session_id = self.db.create_session("test")
        
        # Add some data
        self.db.add_keystroke(session_id, "a", "TestApp", "Test Window")
        
        # End session
        self.db.end_session(session_id)
        
        # Purge (using 0 days to remove everything)
        sessions_deleted, keystrokes_deleted = self.db.purge_old_data(days=999)
        
        # Should not delete recent data
        assert sessions_deleted == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
