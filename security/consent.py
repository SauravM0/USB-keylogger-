"""
Consent management module.
Handles user consent for data capture and provides transparent information.
"""

import json
import os
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime


class ConsentManager:
    """Manages user consent for keystroke and clipboard capture."""
    
    def __init__(self, config_dir: str = "."):
        """
        Initialize consent manager.
        
        Args:
            config_dir: Directory to store consent configuration
        """
        self.config_dir = Path(config_dir)
        self.consent_file = self.config_dir / ".consent_given"
        self.config_file = self.config_dir / "config.json"
        
    def has_consent(self) -> bool:
        """
        Check if user has given consent.
        
        Returns:
            True if consent has been given and is valid
        """
        if not self.consent_file.exists():
            return False
            
        try:
            with open(self.consent_file, 'r') as f:
                data = json.load(f)
                return data.get('consent_given', False)
        except (json.JSONDecodeError, IOError):
            return False
    
    def grant_consent(self, user_name: Optional[str] = None) -> None:
        """
        Record that user has granted consent.
        
        Args:
            user_name: Optional username for consent record
        """
        consent_data = {
            'consent_given': True,
            'timestamp': datetime.now().isoformat(),
            'user': user_name or 'Anonymous',
            'version': '1.0.0'
        }
        
        self.config_dir.mkdir(exist_ok=True)
        with open(self.consent_file, 'w') as f:
            json.dump(consent_data, f, indent=2)
    
    def revoke_consent(self) -> None:
        """Revoke consent and remove consent file."""
        if self.consent_file.exists():
            self.consent_file.unlink()
    
    def get_consent_info(self) -> Optional[Dict]:
        """
        Get consent information.
        
        Returns:
            Dictionary with consent details or None if no consent given
        """
        if not self.consent_file.exists():
            return None
            
        try:
            with open(self.consent_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return None
    
    def save_config(self, config: Dict) -> None:
        """
        Save application configuration.
        
        Args:
            config: Configuration dictionary
        """
        self.config_dir.mkdir(exist_ok=True)
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
    
    def load_config(self) -> Dict:
        """
        Load application configuration.
        
        Returns:
            Configuration dictionary with defaults
        """
        defaults = {
            'clipboard_capture': False,
            'screenshot_capture': False,
            'retention_days': 7,
            'encryption_enabled': True,
            'excluded_apps': [],
            'export_format': 'csv',
            'theme': 'light',
            'font_scale': 1.0
        }
        
        if not self.config_file.exists():
            return defaults
            
        try:
            with open(self.config_file, 'r') as f:
                user_config = json.load(f)
                defaults.update(user_config)
                return defaults
        except (json.JSONDecodeError, IOError):
            return defaults
    
    @staticmethod
    def get_consent_text() -> str:
        """
        Get the consent dialog text.
        
        Returns:
            Formatted consent text
        """
        return """
SYSTEM ACTIVITY MONITOR - INFORMED CONSENT

PURPOSE:
This application monitors and analyzes system login/session events, device connections, and 
optionally keystroke patterns to help you understand your system usage, device activity, and 
computer habits. All data is stored locally on your device.

DATA CAPTURED:
• System login/logout events (user, time, session type: console/RDP/SSH)
• Screen lock/unlock events
• Device connection/disconnection events (USB, Bluetooth, displays)
• Device metadata (vendor ID, product ID, device name, mount points)
• Keystroke events (keys pressed, timing, if keystroke capture enabled)
• Active application/window titles (if keystroke capture enabled)
• Clipboard data (ONLY if you explicitly enable it in settings)
• Session metadata (start/stop times, durations)

DATA NOT CAPTURED:
• Passwords or secure input fields (automatically redacted)
• File contents from connected storage devices
• Network traffic or communications
• Bluetooth pairing keys or security credentials

STORAGE & RETENTION:
• All data is stored in a local SQLite database on your device
• Optional encryption with your passphrase (AES-256-GCM)
• Configurable automatic deletion after 1, 7, or 30 days
• No data is transmitted over the network

YOUR RIGHTS:
• You can pause or stop recording at any time
• You can delete all data instantly using "Panic Delete"
• You can revoke consent at any time in Settings
• You can export your data in CSV/TXT format

TRANSPARENCY COMMITMENTS:
• This app NEVER runs hidden or in stealth mode
• A visible "Logging Active" indicator is always shown when recording
• The app does NOT auto-start with your system
• You have full control over when capture starts and stops

ETHICAL USE:
This tool is designed for personal productivity analysis and self-study. Do not use it to:
• Monitor others without their explicit knowledge and consent
• Capture sensitive information from shared computers
• Violate any applicable privacy laws or regulations

By clicking "I Consent," you acknowledge that you understand:
1. What data is captured and how it's stored
2. Your rights to pause, stop, and delete data
3. The ethical responsibilities of using this tool

Do you consent to this data capture?
"""

    @staticmethod
    def get_study_info() -> str:
        """
        Get detailed study information for the About section.
        
        Returns:
            Formatted study information
        """
        return """
STUDY INFORMATION

Project: Keystroke Analysis for Personal Productivity
Version: 1.0.0

RESEARCH OBJECTIVES:
• Analyze personal typing patterns and productivity metrics
• Understand application usage and time allocation
• Identify opportunities for workflow optimization
• Generate insights into work habits

DATA CATEGORIES:
1. Keystroke Events
   - Individual key presses with timestamps
   - Inter-key interval timing
   - No content reconstruction (analysis only)

2. Application Context
   - Active window/application title
   - Used to categorize activity by tool

3. Session Metadata
   - Recording start/end times
   - Total keystroke counts
   - Session duration

4. Optional Clipboard (Disabled by Default)
   - Text clipboard content only
   - Requires explicit opt-in
   - Visible indicator when active

SECURITY MEASURES:
• AES-256-GCM encryption at rest
• Unique nonces for each encrypted record
• Secure passphrase-based key derivation (PBKDF2)
• Automatic redaction of password fields
• No network transmission of data

DATA RETENTION:
• User-configurable: 1, 7, or 30 days
• Automatic purge of old records
• Instant deletion via "Panic Delete" button
• Complete removal including encryption keys

PRIVACY BY DESIGN:
• Local-only storage (no cloud sync)
• No telemetry or analytics collection
• No third-party data sharing
• Open source and auditable code

REVOCATION:
You may revoke consent at any time through Settings → Privacy → Revoke Consent.
Revoking consent will immediately stop all capture and optionally delete all data.

CONTACT & SUPPORT:
For questions about this study or your data rights, please refer to the README.md
file included with this application.
"""
