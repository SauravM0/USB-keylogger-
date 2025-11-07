#!/usr/bin/env python3
"""
Utility script to grant consent without showing the dialog.
Use this if the consent dialog isn't visible.
"""

from security import ConsentManager

print("=" * 60)
print("GRANTING CONSENT AUTOMATICALLY")
print("=" * 60)

consent_mgr = ConsentManager()

if consent_mgr.has_consent():
    print("\n✓ Consent already granted.")
    info = consent_mgr.get_consent_info()
    if info:
        print(f"  Granted on: {info.get('timestamp', 'Unknown')}")
        print(f"  Version: {info.get('version', 'Unknown')}")
else:
    print("\n→ Granting consent now...")
    consent_mgr.grant_consent(user_name="User")
    print("✓ Consent granted successfully!")

print("\nYou can now run: python main.py")
print("The main application window should appear.")
print("=" * 60)
