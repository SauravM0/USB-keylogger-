@echo off
echo Running specific tests...
python -m pytest tests/test_capture.py::TestKeystrokeCapture::test_redacted_keystroke_callback tests/test_capture.py::TestKeystrokeCapture::test_multiple_password_keywords -v --tb=short > test_check_output.txt 2>&1
echo Tests completed. Check test_check_output.txt for results.
type test_check_output.txt
