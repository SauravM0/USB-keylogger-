#!/usr/bin/env python3
"""
Script to create all test files for malware detection testing.
"""

import os

def create_test_files():
    """Create all test files in the test directory."""
    test_dir = r"c:\Users\Alexa\OneDrive\Desktop\USB-keylogger-\test_malware_samples"
    
    # Ensure directory exists
    os.makedirs(test_dir, exist_ok=True)
    
    # Create clean file
    with open(os.path.join(test_dir, "clean_file.txt"), "w") as f:
        f.write("This is a clean test file with normal content.\n")
        f.write("It should be detected as clean by the malware scanner.\n")
    
    # Create suspicious script
    with open(os.path.join(test_dir, "suspicious_script.bat"), "w") as f:
        f.write("@echo off\n")
        f.write("REM This script might be flagged as suspicious\n")
        f.write("echo Running suspicious operations...\n")
        f.write("REM Contains suspicious patterns that should trigger YARA detection\n")
    
    # Create autoexec file
    with open(os.path.join(test_dir, "autoexec.bat"), "w") as f:
        f.write("@echo off\n")
        f.write("REM Auto-executing batch file\n")
        f.write("net user administrator /active:yes\n")
        f.write("REM This file should be detected as suspicious by YARA rules\n")
    
    # Create EICAR test file
    eicar_content = r"X5O!P%@AP[4\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
    with open(os.path.join(test_dir, "eicar_test.exe"), "w") as f:
        f.write(eicar_content)
    
    print(f"Created all test files in: {test_dir}")
    print("Files created:")
    for file in os.listdir(test_dir):
        print(f"  - {file}")

if __name__ == "__main__":
    create_test_files()