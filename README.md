# Keystroke Analyzer - Ethical Recording Application

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests](https://img.shields.io/badge/tests-passing-brightgreen.svg)]()

An ethical, transparent desktop application for analyzing personal keystroke patterns and productivity metrics. Built with Python, Tkinter, and SQLite, featuring strong privacy safeguards and user consent requirements.

## ⚠️ Ethical Use Statement

**This tool is designed EXCLUSIVELY for personal productivity analysis and self-study.**

### This Application:
✅ NEVER runs hidden or in stealth mode  
✅ Shows a prominent "RECORDING" indicator when active  
✅ NEVER auto-starts with your system  
✅ Requires explicit user consent before any capture  
✅ Automatically redacts password fields  
✅ Provides instant "Panic Delete" functionality  
✅ Stores all data locally (no network transmission)

### Do NOT Use This To:
❌ Monitor others without their explicit knowledge and consent  
❌ Capture sensitive information from shared computers  
❌ Violate any applicable privacy laws or regulations  
❌ Spy on employees, family members, or anyone else

**You are responsible for complying with all applicable laws in your jurisdiction.**

---

## 🎯 Features

### Core Functionality
- **Real-time Keystroke Capture** - Track typing patterns with millisecond precision
- **Application Context** - Records active application and window titles
- **Session Management** - Organize captures into discrete sessions
- **Analytics Dashboard** - WPM calculation, key frequency, and activity patterns
- **Clipboard Monitoring** - Optional text clipboard capture (disabled by default)

### Privacy & Security
- **AES-256-GCM Encryption** - Military-grade encryption with unique nonces
- **Automatic Redaction** - Password fields and secure inputs never logged
- **Consent Management** - Mandatory informed consent on first launch
- **Panic Delete** - Instant, secure deletion of all data
- **Local Storage Only** - No cloud sync, no network transmission
- **Configurable Retention** - Auto-purge data after 1, 7, or 30 days

### User Experience
- **Modern Tkinter UI** - Clean, responsive interface with accessibility features
- **Tabbed Interface** - Dashboard, Sessions, Analytics, Settings, About
- **Status Banner** - Always-visible recording indicator
- **Export Functionality** - CSV/TXT export with explicit confirmation
- **High Contrast Theme** - Support for visually impaired users
- **Font Scaling** - Adjustable font sizes

---

## 📋 Table of Contents

- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage Guide](#usage-guide)
- [Architecture](#architecture)
- [Configuration](#configuration)
- [Testing](#testing)
- [Ethical Guidelines](#ethical-guidelines)
- [FAQ](#faq)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

---

## 🚀 Installation

### Prerequisites
- Python 3.10 or higher
- pip or poetry package manager
- Windows, macOS, or Linux

### Option 1: Using pip (Recommended)

```bash
# Clone the repository
git clone https://github.com/yourusername/keystroke-analyzer.git
cd keystroke-analyzer

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Option 2: Using Poetry

```bash
# Install poetry if not already installed
pip install poetry

# Clone the repository
git clone https://github.com/yourusername/keystroke-analyzer.git
cd keystroke-analyzer

# Install dependencies
poetry install

# Activate virtual environment
poetry shell
```

### Platform-Specific Notes

#### Windows
- No additional dependencies required
- Tested on Windows 10/11

#### macOS
- May require accessibility permissions for keystroke capture
- Grant permissions in System Preferences → Security & Privacy → Accessibility

#### Linux
- May require `xdotool` for window title detection:
  ```bash
  sudo apt-get install xdotool  # Debian/Ubuntu
  sudo dnf install xdotool       # Fedora
  ```

---

## 🎬 Quick Start

1. **Install dependencies** (see Installation section)

2. **Run the application:**
   ```bash
   python main.py
   ```

3. **Grant consent** - Read and accept the informed consent dialog

4. **Start recording** - Click the "▶ Start Recording" button

5. **View analytics** - Navigate to the Analytics tab for insights

6. **Stop recording** - Click "⏹ Stop" when done

7. **Optional: Panic Delete** - Use "🗑 PANIC DELETE" to erase all data instantly

---

## 📖 Usage Guide

### First Launch - Consent Dialog

On first launch, you'll see an informed consent dialog explaining:
- What data is captured
- How it's stored and protected
- Your rights and controls
- Ethical use requirements

**You must accept this consent to use the application.**

### Dashboard Tab

The Dashboard provides:
- **Start/Pause/Stop Controls** - Manage capture sessions
- **Session Timer** - Duration of current recording
- **Keystroke Count** - Total keystrokes in current session
- **Active Application** - Currently focused app/window
- **Panic Delete Button** - Emergency data deletion

### Sessions Tab

View your recording history:
- Session ID, start/end times
- Keystroke counts
- Active/completed status
- Refresh button to update list

### Analytics Tab

Comprehensive insights including:
- **WPM (Words Per Minute)** - Typing speed estimates
- **Key Frequency** - Most commonly pressed keys
- **Per-App Activity** - Time spent in each application
- **Inter-Key Intervals** - Timing pattern analysis
- **Hourly Distribution** - Activity by time of day

### Settings Tab

Configure application behavior:
- **Privacy & Consent** - Revoke consent, manage permissions
- **Data Retention** - Set auto-deletion period (1/7/30 days)
- **Encryption** - Enable/disable encryption, set passphrase
- **Excluded Apps** - List apps to exclude from capture
- **Export Format** - Choose CSV or TXT for exports

### About Tab

Information about:
- Project purpose and features
- Ethical commitments
- Privacy & security measures
- Your rights
- Technical stack
- License

---

## 🏗️ Architecture

### Project Structure

```
keystroke-analyzer/
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
├── pyproject.toml         # Poetry configuration
├── README.md              # This file
├── LICENSE                # MIT License
├── .gitignore            # Git ignore rules
│
├── security/             # Security & consent management
│   ├── __init__.py
│   ├── consent.py        # Consent manager
│   └── encryption.py     # AES-GCM encryption
│
├── storage/              # Database operations
│   ├── __init__.py
│   └── database.py       # SQLite schema & queries
│
├── capture/              # Keystroke & clipboard capture
│   ├── __init__.py
│   ├── keystroke_capture.py   # Keyboard event handling
│   └── clipboard_capture.py   # Clipboard monitoring
│
├── analytics/            # Data analysis
│   ├── __init__.py
│   └── analyzer.py       # WPM, frequency, patterns
│
├── ui/                   # Tkinter interface
│   ├── __init__.py
│   ├── main_window.py    # Main application window
│   ├── tabs.py           # Tab implementations
│   └── consent_dialog.py # Consent UI
│
└── tests/                # Unit tests
    ├── __init__.py
    ├── test_security.py
    ├── test_storage.py
    ├── test_capture.py
    └── test_analytics.py
```

### Module Descriptions

#### `security/`
- **consent.py**: Manages user consent, stores consent records, provides consent text
- **encryption.py**: AES-256-GCM encryption with PBKDF2 key derivation, unique nonces

#### `storage/`
- **database.py**: SQLite operations, schema management, CRUD for sessions/keystrokes/clipboard

#### `capture/`
- **keystroke_capture.py**: Cross-platform keyboard event capture, redaction logic
- **clipboard_capture.py**: Polling-based clipboard monitoring (opt-in)

#### `analytics/`
- **analyzer.py**: Statistical analysis, WPM calculation, frequency analysis, heatmaps

#### `ui/`
- **main_window.py**: Main Tkinter window, status banner, menu bar
- **tabs.py**: Dashboard, Sessions, Analytics, Settings, About tab implementations
- **consent_dialog.py**: Modal consent dialog shown on first launch

---

## ⚙️ Configuration

### Configuration File

Settings are stored in `config.json` (created after first launch):

```json
{
  "clipboard_capture": false,
  "screenshot_capture": false,
  "retention_days": 7,
  "encryption_enabled": true,
  "excluded_apps": ["chrome.exe", "firefox.exe"],
  "export_format": "csv",
  "theme": "light",
  "font_scale": 1.0
}
```

### Environment Variables

None required. All configuration is stored locally.

### Database Location

SQLite database is stored as `keystroke_data.db` in the application directory.

### Encryption

Encryption salt is stored in database metadata. Passphrase must be provided by user or configured in settings.

---

## 🧪 Testing

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_security.py -v

# Run specific test
pytest tests/test_capture.py::TestKeystrokeCapture::test_password_field_detection -v
```

### Test Coverage

The test suite covers:
- ✅ Encryption/decryption with unique nonces
- ✅ Consent management and persistence
- ✅ Password field redaction
- ✅ Database CRUD operations
- ✅ Panic delete functionality
- ✅ Analytics calculations
- ✅ Export functionality

### Continuous Integration

Tests are automatically run on:
- Every commit
- Pull requests
- Before releases

---

## 🛡️ Ethical Guidelines

### Legal Compliance

**Know Your Local Laws:**
- United States: ECPA, CFAA, state wiretapping laws
- European Union: GDPR applies if monitoring others
- Other jurisdictions: Consult local privacy and surveillance laws

**This tool is for PERSONAL USE only.** Using it to monitor others without consent may be illegal.

### Best Practices

1. **Only Monitor Yourself** - Use only on your own devices
2. **Secure Your Data** - Use strong passphrase, enable encryption
3. **Regular Purges** - Set appropriate retention period
4. **Mind Shared Devices** - Never use on public or shared computers
5. **Be Transparent** - If others use your device, disable capture
6. **Respect Privacy** - Don't attempt to bypass redaction features

### Red Flags - Do NOT:

❌ Install on someone else's computer without their knowledge  
❌ Use to capture someone else's passwords or credentials  
❌ Attempt to hide or disguise the application  
❌ Modify redaction code to capture password fields  
❌ Export and share data containing others' activities  
❌ Use for employee monitoring without proper authorization

---

## ❓ FAQ

### General Questions

**Q: Is this a keylogger?**  
A: Technically yes, but with critical differences: it requires consent, shows visible indicators, includes redaction, and is designed for personal productivity analysis—not surveillance.

**Q: Can this capture passwords?**  
A: No. Password fields are automatically detected and redacted. The captured data shows `<REDACTED>` instead of actual keystrokes.

**Q: Does it send data over the network?**  
A: Absolutely not. All data stays local on your device. There are zero network calls in the codebase.

**Q: Can I use this to monitor my children?**  
A: Legally complex. Consult a lawyer. We recommend open conversation rather than covert monitoring.

### Technical Questions

**Q: Why does it need accessibility permissions (macOS)?**  
A: To capture keyboard events. This is required by the operating system for any keyboard monitoring app.

**Q: How secure is the encryption?**  
A: We use AES-256-GCM (AEAD cipher) with PBKDF2 key derivation (100,000 iterations). Each encrypted value uses a unique random nonce. This is military-grade encryption.

**Q: Can I recover data after Panic Delete?**  
A: No. The database file is overwritten with random data before deletion. Recovery is not possible.

**Q: Does it work on Windows/Mac/Linux?**  
A: Yes, all three. Some features (like clipboard monitoring) may have minor differences across platforms.

### Privacy Questions

**Q: Who can access my data?**  
A: Only you. Data is stored locally in an SQLite file on your device.

**Q: What if I lose my encryption passphrase?**  
A: Your data cannot be decrypted. There is no recovery mechanism (by design).

**Q: Can I export my data?**  
A: Yes, to CSV or TXT format. Export requires explicit confirmation to prevent accidental leaks.

---

## 🔧 Troubleshooting

### Common Issues

#### Application won't start

```bash
# Check Python version
python --version  # Should be 3.10+

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall

# Check for error messages
python main.py
```

#### "Permission Denied" errors (macOS)

Grant accessibility permissions:
1. System Preferences → Security & Privacy
2. Privacy → Accessibility
3. Add Python/Terminal and grant permission

#### Keyboard capture not working (Linux)

Install required packages:
```bash
sudo apt-get install python3-xlib xdotool
```

#### Database errors

Delete and recreate:
```bash
# Backup if needed
cp keystroke_data.db keystroke_data.db.backup

# Delete (will be recreated)
rm keystroke_data.db
```

### Debug Mode

Enable verbose logging:
```python
# In main.py, add at top:
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Getting Help

1. Check this README thoroughly
2. Review error messages carefully
3. Search existing GitHub issues
4. Create a new issue with:
   - OS and version
   - Python version
   - Full error message/traceback
   - Steps to reproduce

---

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

### Code of Conduct

- Be respectful and professional
- Focus on ethical use cases only
- No features that enable surveillance or abuse

### Development Setup

```bash
# Fork and clone
git clone https://github.com/yourusername/keystroke-analyzer.git
cd keystroke-analyzer

# Create feature branch
git checkout -b feature/your-feature-name

# Install dev dependencies
pip install -r requirements.txt
pip install pytest pytest-cov black flake8

# Make changes and add tests
# ...

# Run tests
pytest

# Format code
black .

# Lint
flake8 .

# Commit and push
git add .
git commit -m "Add feature: description"
git push origin feature/your-feature-name
```

### Pull Request Process

1. Update README if adding features
2. Add tests for new functionality
3. Ensure all tests pass
4. Update CHANGELOG.md
5. Request review

### Feature Requests

Open an issue with:
- Clear description of feature
- Use case explanation
- Mockups/examples if applicable
- Why it aligns with ethical use

---

## 📄 License

MIT License

Copyright (c) 2024 Keystroke Analyzer Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

## 🙏 Acknowledgments

- **pynput** - Cross-platform keyboard/mouse event library
- **cryptography** - Cryptographic recipes and primitives
- **Python** - The language that makes this possible
- **Tkinter** - Built-in GUI framework

---

## 📞 Contact & Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/keystroke-analyzer/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/keystroke-analyzer/discussions)
- **Security**: Report vulnerabilities privately via GitHub Security Advisories

---

## 🔒 Security Disclosure

If you discover a security vulnerability, please:
1. **Do NOT** open a public issue
2. Email details to security@example.com (or use GitHub Security Advisory)
3. Allow reasonable time for fix before public disclosure
4. We will credit you in release notes (if desired)

---

**Built with ❤️ for ethical productivity analysis**

*Last updated: 2024*
