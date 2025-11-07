"""
Unit tests for storage module (database operations).
"""

import pytest
import os
import tempfile
from datetime import datetime, timedelta
from storage import Database, Session


class TestDatabase:
    """Tests for Database class."""
    
    @pytest.fixture
    def temp_db(self):
        """Create temporary database for tests."""
        fd, path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        db = Database(path)
        yield db
        db.close()
        if os.path.exists(path):
            os.remove(path)
    
    def test_create_session(self, temp_db):
        """Test creating a new session."""
        session_id = temp_db.create_session(notes="Test session")
        assert session_id > 0
        
        # Verify session exists
        session = temp_db.get_active_session()
        assert session is not None
        assert session.id == session_id
        assert session.is_active
        assert session.notes == "Test session"
    
    def test_end_session(self, temp_db):
        """Test ending an active session."""
        session_id = temp_db.create_session()
        temp_db.end_session(session_id)
        
        # Session should no longer be active
        active_session = temp_db.get_active_session()
        assert active_session is None
    
    def test_add_keystroke(self, temp_db):
        """Test adding keystroke events."""
        session_id = temp_db.create_session()
        
        temp_db.add_keystroke(
            session_id=session_id,
            key='a',
            app_name='TestApp',
            window_title='Test Window',
            is_encrypted=False
        )
        
        keystrokes = temp_db.get_keystrokes_for_session(session_id)
        assert len(keystrokes) == 1
        assert keystrokes[0].key == 'a'
        assert keystrokes[0].app_name == 'TestApp'
    
    def test_keystroke_count_updates(self, temp_db):
        """Test that session keystroke count updates."""
        session_id = temp_db.create_session()
        
        # Add multiple keystrokes
        for i in range(5):
            temp_db.add_keystroke(session_id, f'key_{i}')
        
        # Get session and check count
        sessions = temp_db.get_all_sessions()
        assert len(sessions) == 1
        assert sessions[0].keystroke_count == 5
    
    def test_add_clipboard_event(self, temp_db):
        """Test adding clipboard events."""
        session_id = temp_db.create_session()
        
        temp_db.add_clipboard_event(
            session_id=session_id,
            content="Test clipboard content",
            is_encrypted=False
        )
        
        # Clipboard events are stored but we don't have a getter yet
        # Just verify no errors
    
    def test_get_all_sessions(self, temp_db):
        """Test retrieving all sessions."""
        # Create multiple sessions
        temp_db.create_session(notes="Session 1")
        temp_db.create_session(notes="Session 2")
        temp_db.create_session(notes="Session 3")
        
        sessions = temp_db.get_all_sessions()
        assert len(sessions) == 3
        assert all(isinstance(s, Session) for s in sessions)
    
    def test_get_recent_keystrokes(self, temp_db):
        """Test getting recent keystrokes across sessions."""
        session_id = temp_db.create_session()
        
        # Add keystrokes
        for i in range(10):
            temp_db.add_keystroke(session_id, f'key_{i}')
        
        recent = temp_db.get_recent_keystrokes(limit=5)
        assert len(recent) == 5
    
    def test_purge_old_data(self, temp_db):
        """Test purging old data."""
        # Create a session and add keystrokes
        session_id = temp_db.create_session()
        temp_db.add_keystroke(session_id, 'test_key')
        temp_db.end_session(session_id)
        
        # Purge data older than 0 days (everything)
        sessions_deleted, keystrokes_deleted = temp_db.purge_old_data(days=0)
        
        # All data should be deleted
        assert sessions_deleted > 0
        assert keystrokes_deleted > 0
        
        sessions = temp_db.get_all_sessions()
        assert len(sessions) == 0
    
    def test_metadata_storage(self, temp_db):
        """Test metadata get/set."""
        temp_db.set_metadata('test_key', 'test_value')
        value = temp_db.get_metadata('test_key')
        assert value == 'test_value'
        
        # Non-existent key should return None
        value = temp_db.get_metadata('nonexistent')
        assert value is None
    
    def test_metadata_update(self, temp_db):
        """Test updating metadata."""
        temp_db.set_metadata('key', 'value1')
        temp_db.set_metadata('key', 'value2')
        
        value = temp_db.get_metadata('key')
        assert value == 'value2'
    
    def test_get_statistics(self, temp_db):
        """Test database statistics."""
        session_id = temp_db.create_session()
        temp_db.add_keystroke(session_id, 'a')
        temp_db.add_keystroke(session_id, 'b')
        
        stats = temp_db.get_statistics()
        assert stats['total_sessions'] == 1
        assert stats['active_sessions'] == 1
        assert stats['total_keystrokes'] == 2
        assert stats['db_size_bytes'] > 0
    
    def test_export_to_csv(self, temp_db):
        """Test CSV export."""
        import csv
        
        session_id = temp_db.create_session()
        temp_db.add_keystroke(session_id, 'a', 'TestApp', 'TestWindow')
        
        fd, csv_path = tempfile.mkstemp(suffix='.csv')
        os.close(fd)
        
        try:
            temp_db.export_to_csv(csv_path)
            
            # Verify CSV file was created
            assert os.path.exists(csv_path)
            
            # Read and verify contents
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                rows = list(reader)
                
                # Should have header + data rows
                assert len(rows) >= 2
                assert 'Timestamp' in rows[0]
                assert 'Key' in rows[0]
        
        finally:
            if os.path.exists(csv_path):
                os.remove(csv_path)
    
    def test_panic_delete(self, temp_db):
        """Test panic delete functionality."""
        db_path = temp_db.db_path
        
        # Create some data
        session_id = temp_db.create_session()
        temp_db.add_keystroke(session_id, 'test')
        
        # Perform panic delete
        success = temp_db.panic_delete()
        assert success
        
        # Database file should be deleted
        assert not os.path.exists(db_path)
    
    def test_encrypted_keystroke_flag(self, temp_db):
        """Test that encrypted flag is stored correctly."""
        session_id = temp_db.create_session()
        
        temp_db.add_keystroke(session_id, 'encrypted_data', is_encrypted=True)
        temp_db.add_keystroke(session_id, 'plain_data', is_encrypted=False)
        
        keystrokes = temp_db.get_keystrokes_for_session(session_id)
        assert keystrokes[0].is_encrypted is True
        assert keystrokes[1].is_encrypted is False


def test_session_dataclass():
    """Test Session dataclass."""
    session = Session(
        id=1,
        start_time=datetime.now(),
        end_time=None,
        keystroke_count=100,
        is_active=True,
        notes="Test"
    )
    
    assert session.id == 1
    assert session.keystroke_count == 100
    assert session.is_active is True
    assert session.notes == "Test"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
