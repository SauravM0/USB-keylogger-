# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2024-11-07

### Added - Initial Release

#### Core Features
- Real-time keystroke capture with timing analysis
- Cross-platform support (Windows, macOS, Linux)
- Application context tracking (active window/app)
- Session management with start/stop/pause controls
- SQLite database for local storage
- AES-256-GCM encryption with unique nonces
- PBKDF2 key derivation (100,000 iterations)

#### Privacy & Security
- Mandatory informed consent dialog on first launch
- Automatic password field redaction
- Configurable app exclusion list
- Panic delete functionality with secure overwrite
- Configurable data retention (1, 7, 30 days)
- No network transmission (100% local)

#### Analytics
- WPM (Words Per Minute) calculation
- Key frequency analysis
- Per-application activity tracking
- Inter-key interval statistics
- Hourly activity distribution
- Daily summary reports
- Heatmap data generation

#### User Interface
- Modern Tkinter UI with tabbed interface
- Dashboard with live statistics
- Sessions history browser
- Analytics display
- Settings configuration
- About/study information
- Prominent status banner (RECORDING indicator)
- High contrast support
- Font scaling
- Keyboard navigation

#### Optional Features
- Clipboard monitoring (disabled by default)
- CSV/TXT export with confirmation dialogs
- Theme toggle (light mode)

#### Testing & Documentation
- Comprehensive unit test suite (35+ tests)
- 80%+ code coverage
- Detailed README with ethical guidelines
- API documentation in docstrings
- Self-audit checklist (ETHICAL_AUDIT.md)

#### Platform Support
- Windows 10/11 - Full support
- macOS 10.14+ - Full support (requires accessibility permissions)
- Linux (Ubuntu/Debian/Fedora) - Full support (xdotool recommended)

### Security
- Type hints throughout codebase
- Input validation
- Error handling and logging
- Secure file operations
- Memory cleanup on exit

### Documentation
- Comprehensive README.md
- Ethical use policy
- Installation instructions
- Usage guide
- Architecture overview
- FAQ section
- Troubleshooting guide
- Contributing guidelines

---

## [Unreleased]

### Planned Features
- Dark theme implementation
- Multi-language support
- Advanced analytics visualizations
- Activity timeline view
- Customizable redaction rules
- Import/restore functionality
- Screenshot capture (opt-in)
- Automated backup scheduling

### Under Consideration
- Browser extension integration
- Productivity scoring
- Goal tracking
- Custom report generation
- Data visualization improvements
- macOS notification center integration

---

## Version History

- **1.0.0** (2024-11-07) - Initial release
  - Full feature set
  - Comprehensive testing
  - Production-ready

---

## Ethical Standards

All releases adhere to:
- ✅ No stealth features
- ✅ No auto-start
- ✅ Visible recording indicator
- ✅ Mandatory consent
- ✅ Password field redaction
- ✅ AES-GCM encryption
- ✅ Panic delete functionality
- ✅ Explicit export confirmation
- ✅ Comprehensive ethical documentation
- ✅ Cross-platform fallback handling

---

## Breaking Changes

None (initial release)

---

## Migration Guide

Not applicable (initial release)

---

## Contributors

See GitHub contributors page for full list of contributors.

---

## Security Advisories

No known vulnerabilities at time of release.

Report security issues privately via GitHub Security Advisories.

---

**Note**: This project prioritizes ethical use and transparency. Features that enable stealth or surveillance will never be added.
