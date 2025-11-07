"""
Unit tests for capture module (keystroke and clipboard capture).
Tests include redaction rules.
"""

import pytest
from datetime import datetime
from capture import KeystrokeCapture, ClipboardCapture


class TestKeystrokeCapture:
    """Tests for KeystrokeCapture class."""
    
    def test_initialization(self):
        """Test basic initialization."""
        capture = KeystrokeCapture()
        assert not capture.is_capturing
        assert not capture.is_paused
    
    def test_password_field_detection(self):
        """Test that password fields are detected correctly."""
        capture = KeystrokeCapture()
        
        # Set window title with password keyword
        capture.current_window = "Enter Password"
        assert capture._is_password_field()
        
        capture.current_window = "Login - Enter Credentials"
        assert capture._is_password_field()
        
        capture.current_window = "Secure Authentication"
        assert capture._is_password_field()
        
        capture.current_window = "sudo command prompt"
        assert capture._is_password_field()
        
        # Normal window should not be detected
        capture.current_window = "Notepad - Document1"
        assert not capture._is_password_field()
    
    def test_redaction_for_password_fields(self):
        """Test that keystrokes in password fields are redacted."""
        capture = KeystrokeCapture()
        
        # Simulate password field
        capture.current_window = "Enter Password"
        assert capture._should_redact()
        
        # Normal field
        capture.current_window = "Text Editor"
        assert not capture._should_redact()
    
    def test_excluded_apps(self):
        """Test app exclusion functionality."""
        capture = KeystrokeCapture()
        
        # Add excluded app
        capture.add_excluded_app("chrome.exe")
        assert "chrome.exe" in capture.excluded_apps
        
        # Simulate being in excluded app
        capture.current_app = "chrome.exe"
        assert capture._should_redact()
        
        # Remove from exclusion
        capture.remove_excluded_app("chrome.exe")
        assert "chrome.exe" not in capture.excluded_apps
    
    def test_key_formatting(self):
        """Test key formatting for storage."""
        from pynput.keyboard import Key, KeyCode
        
        capture = KeystrokeCapture()
        
        # Test special key
        formatted = capture._format_key(Key.enter)
        assert formatted == "<enter>"
        
        # Test character key
        char_key = KeyCode.from_char('a')
        formatted = capture._format_key(char_key)
        assert formatted == 'a'
    
    def test_capture_callbacks(self):
        """Test that callbacks are invoked correctly."""
        captured_keys = []
        
        def on_keystroke(key, timestamp, app_name, window_title):
            captured_keys.append(key)
        
        capture = KeystrokeCapture(on_keystroke=on_keystroke)
        
        # Simulate keystroke (without actually pressing keys)
        # This tests the callback mechanism
        from pynput.keyboard import KeyCode
        key = KeyCode.from_char('a')
        
        capture.is_capturing = True
        capture.current_app = "TestApp"
        capture.current_window = "TestWindow"
        capture._on_press(key)
        
        assert len(captured_keys) == 1
        assert captured_keys[0] == 'a'
    
    def test_redacted_keystroke_callback(self):
        """Test that password field keystrokes are redacted in callbacks."""
        captured_keys = []
        
        def on_keystroke(key, timestamp, app_name, window_title):
            captured_keys.append(key)
        
        capture = KeystrokeCapture(on_keystroke=on_keystroke)
        
        # Simulate keystroke in password field
        from pynput.keyboard import KeyCode
        key = KeyCode.from_char('s')
        
        capture.is_capturing = True
        capture.current_app = "TestApp"
        capture.current_window = "Enter Password"  # Password field
        capture._on_press(key)
        
        assert len(captured_keys) == 1
        assert captured_keys[0] == "<REDACTED>"
    
    def test_pause_resume(self):
        """Test pause and resume functionality."""
        capture = KeystrokeCapture()
        capture.is_capturing = True
        
        # Pause
        capture.pause()
        assert capture.is_paused
        
        # Resume
        capture.resume()
        assert not capture.is_paused
    
    def test_get_status(self):
        """Test status reporting."""
        capture = KeystrokeCapture()
        capture.current_app = "TestApp"
        capture.current_window = "TestWindow"
        capture.add_excluded_app("excluded.exe")
        
        status = capture.get_status()
        assert status['is_capturing'] is False
        assert status['is_paused'] is False
        assert status['current_app'] == "TestApp"
        assert status['current_window'] == "TestWindow"
        assert "excluded.exe" in status['excluded_apps']
    
    def test_multiple_password_keywords(self):
        """Test various password-related keywords."""
        capture = KeystrokeCapture()
        
        password_titles = [
            "Password Entry",
            "Login Form",
            "Sign In",
            "Authentication Required",
            "Enter Credentials",
            "Secure Input",
            "PIN Entry",
            "Passphrase Required"
        ]
        
        for title in password_titles:
            capture.current_window = title
            assert capture._is_password_field(), f"Failed to detect password field: {title}"


class TestClipboardCapture:
    """Tests for ClipboardCapture class."""
    
    def test_initialization(self):
        """Test basic initialization."""
        capture = ClipboardCapture()
        assert not capture.is_capturing
    
    def test_callback_mechanism(self):
        """Test that clipboard callback is invoked."""
        captured_content = []
        
        def on_clipboard_change(content, timestamp):
            captured_content.append(content)
        
        capture = ClipboardCapture(on_clipboard_change=on_clipboard_change)
        
        # Note: We can't easily test actual clipboard monitoring without
        # modifying the clipboard, so we just verify the callback setup
        assert capture.on_clipboard_change is not None
    
    def test_get_status(self):
        """Test status reporting."""
        capture = ClipboardCapture()
        status = capture.get_status()
        
        assert 'is_capturing' in status
        assert 'poll_interval' in status
        assert status['is_capturing'] is False
        assert status['poll_interval'] > 0


def test_redaction_keyword_coverage():
    """Test that redaction covers common password scenarios."""
    capture = KeystrokeCapture()
    
    # Common password-related window titles
    test_cases = [
        ("Windows Security - Enter Password", True),
        ("Chrome - Sign In", True),
        ("sudo apt-get install", True),
        ("Notepad - Untitled", False),
        ("Visual Studio Code", False),
        ("Terminal - bash", False),
        ("passWORD manager", True),  # Case insensitive
        ("LOGIN prompt", True),
    ]
    
    for title, should_redact in test_cases:
        capture.current_window = title
        result = capture._is_password_field()
        assert result == should_redact, \
            f"Expected {should_redact} for '{title}', got {result}"


def test_no_capture_when_paused():
    """Test that keystrokes are not captured when paused."""
    captured_keys = []
    
    def on_keystroke(key, timestamp, app_name, window_title):
        captured_keys.append(key)
    
    capture = KeystrokeCapture(on_keystroke=on_keystroke)
    capture.is_capturing = True
    capture.is_paused = True
    
    from pynput.keyboard import KeyCode
    key = KeyCode.from_char('a')
    capture._on_press(key)
    
    # Should not capture when paused
    assert len(captured_keys) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
