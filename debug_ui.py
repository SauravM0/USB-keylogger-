#!/usr/bin/env python3
"""Debug script to identify UI startup issues."""

import sys
import traceback

print("=" * 60)
print("DEBUG: Testing UI Components")
print("=" * 60)

# Test 1: Import tkinter
print("\n1. Testing tkinter import...")
try:
    import tkinter as tk
    from tkinter import ttk
    print("   ✓ Tkinter imported successfully")
except Exception as e:
    print(f"   ✗ FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 2: Create basic Tk window
print("\n2. Testing basic Tk window creation...")
try:
    root = tk.Tk()
    root.title("Test Window")
    root.geometry("400x300")
    print("   ✓ Tk window created")
    root.withdraw()  # Hide for now
except Exception as e:
    print(f"   ✗ FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 3: Import project modules
print("\n3. Testing project module imports...")
try:
    from security import ConsentManager, EncryptionManager
    print("   ✓ Security modules imported")
    from storage import Database
    print("   ✓ Storage module imported")
    from capture import KeystrokeCapture, ClipboardCapture
    print("   ✓ Capture modules imported")
    from analytics import KeystrokeAnalyzer
    print("   ✓ Analytics module imported")
    from ui import MainWindow
    print("   ✓ UI MainWindow imported")
    from ui.consent_dialog import ConsentDialog
    print("   ✓ UI ConsentDialog imported")
except Exception as e:
    print(f"   ✗ FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 4: Create consent manager
print("\n4. Testing ConsentManager...")
try:
    consent_mgr = ConsentManager()
    config = consent_mgr.load_config()
    has_consent = consent_mgr.has_consent()
    print(f"   ✓ ConsentManager created")
    print(f"   - Has consent: {has_consent}")
    print(f"   - Config: {config}")
except Exception as e:
    print(f"   ✗ FAILED: {e}")
    traceback.print_exc()

# Test 5: Test consent dialog creation
print("\n5. Testing ConsentDialog creation...")
try:
    test_root = tk.Tk()
    test_root.withdraw()
    consent_text = ConsentManager.get_consent_text()
    print(f"   ✓ Got consent text ({len(consent_text)} chars)")
    
    # Don't actually show it, just create it
    # dialog = ConsentDialog(test_root, consent_text)
    # print("   ✓ ConsentDialog created")
    test_root.destroy()
except Exception as e:
    print(f"   ✗ FAILED: {e}")
    traceback.print_exc()

# Test 6: Initialize database
print("\n6. Testing Database initialization...")
try:
    db = Database("test_debug.db")
    print("   ✓ Database created")
    db.close()
    print("   ✓ Database closed")
except Exception as e:
    print(f"   ✗ FAILED: {e}")
    traceback.print_exc()

# Test 7: Create MainWindow (most likely failure point)
print("\n7. Testing MainWindow creation...")
try:
    test_root2 = tk.Tk()
    # Don't use MainWindow yet, test basic window
    test_root2.title("Test Main Window")
    test_root2.geometry("900x700")
    print("   ✓ Basic window configured")
    
    # Test notebook
    notebook = ttk.Notebook(test_root2)
    notebook.pack()
    print("   ✓ Notebook created")
    
    test_root2.withdraw()
    test_root2.destroy()
    print("   ✓ Test window destroyed")
except Exception as e:
    print(f"   ✗ FAILED: {e}")
    traceback.print_exc()

# Test 8: Try importing tabs
print("\n8. Testing tab imports...")
try:
    from ui.tabs import DashboardTab, SessionsTab, AnalyticsTab, SettingsTab, AboutTab
    print("   ✓ All tabs imported successfully")
except Exception as e:
    print(f"   ✗ FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 9: Create a minimal MainWindow
print("\n9. Testing MainWindow instantiation...")
try:
    main_window = MainWindow(
        on_start_capture=lambda: True,
        on_pause_capture=lambda: None,
        on_stop_capture=lambda: None,
        on_panic_delete=lambda: True
    )
    print("   ✓ MainWindow created successfully!")
    print(f"   - Window title: {main_window.root.title()}")
    print(f"   - Window size: {main_window.root.geometry()}")
    
    # Don't run mainloop, just test creation
    main_window.root.destroy()
except Exception as e:
    print(f"   ✗ FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 60)
print("All tests passed! Issue may be in the app.run() flow.")
print("=" * 60)
