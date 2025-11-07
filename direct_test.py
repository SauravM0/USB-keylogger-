#!/usr/bin/env python3
"""Direct test of the fixes without using pytest."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from capture.keystroke_capture import KeystrokeCapture
from pynput.keyboard import KeyCode

def test_password_keywords():
    """Test that PASSWORD_KEYWORDS includes authentication."""
    capture = KeystrokeCapture()
    
    required = ['authentication', 'authenticate', 'credential', 'credentials', 'entry', 'password']
    missing = [k for k in required if k not in capture.PASSWORD_KEYWORDS]
    
    if missing:
        print(f"FAIL: Missing keywords: {missing}")
        return False
    print("PASS: All required keywords present")
    return True

def test_authentication_required_detection():
    """Test that 'Authentication Required' is detected as password field."""
    capture = KeystrokeCapture()
    capture.current_window = "Authentication Required"
    
    if capture._is_password_field():
        print("PASS: 'Authentication Required' detected as password field")
        return True
    else:
        print("FAIL: 'Authentication Required' NOT detected as password field")
        return False

def test_redacted_keystroke_callback():
    """Test that password field keystrokes are redacted in callbacks."""
    captured_keys = []
    
    def on_keystroke(key, timestamp, app_name, window_title):
        captured_keys.append(key)
    
    capture = KeystrokeCapture(on_keystroke=on_keystroke)
    key = KeyCode.from_char('s')
    
    capture.is_capturing = True
    capture.current_app = "TestApp"
    capture.current_window = "Enter Password"  # Password field
    
    # Important: listener is None, so _get_active_window_info() won't be called
    print(f"  listener is None: {capture.listener is None}")
    
    capture._on_press(key)
    
    if len(captured_keys) == 1 and captured_keys[0] == "<REDACTED>":
        print(f"PASS: Keystroke redacted correctly: {captured_keys[0]}")
        return True
    else:
        print(f"FAIL: Expected '<REDACTED>', got: {captured_keys}")
        return False

def test_multiple_password_keywords():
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
    
    all_passed = True
    for title in password_titles:
        capture.current_window = title
        if capture._is_password_field():
            print(f"PASS: '{title}' detected")
        else:
            print(f"FAIL: '{title}' NOT detected")
            all_passed = False
    
    return all_passed

if __name__ == "__main__":
    print("=" * 70)
    print("DIRECT TEST OF PASSWORD FIELD DETECTION FIXES")
    print("=" * 70)
    print()
    
    results = []
    
    print("Test 1: Password Keywords")
    results.append(test_password_keywords())
    print()
    
    print("Test 2: Authentication Required Detection")
    results.append(test_authentication_required_detection())
    print()
    
    print("Test 3: Redacted Keystroke Callback")
    results.append(test_redacted_keystroke_callback())
    print()
    
    print("Test 4: Multiple Password Keywords")
    results.append(test_multiple_password_keywords())
    print()
    
    print("=" * 70)
    if all(results):
        print("✓✓✓ ALL TESTS PASSED ✓✓✓")
        print("=" * 70)
        sys.exit(0)
    else:
        print("❌❌❌ SOME TESTS FAILED ❌❌❌")
        print("=" * 70)
        sys.exit(1)
