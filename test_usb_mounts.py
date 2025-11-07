import os
import sys
import string
from typing import List

def get_removable_drives() -> List[str]:
    """Get all removable/USB drives on Windows."""
    drives = []
    drive_types = {
        0: "Unknown",
        1: "No Root Directory",
        2: "Removable Disk",
        3: "Local Disk",
        4: "Network Drive",
        5: "Compact Disc",
        6: "RAM Disk"
    }
    
    if sys.platform == "win32":
        try:
            import win32file
            drives_list = win32file.GetLogicalDrives()
            for i in range(26):
                if drives_list & (1 << i):
                    drive_letter = f"{chr(65 + i)}:\\"
                    drive_type = win32file.GetDriveType(drive_letter)
                    if drive_type == 2:  # Removable Disk
                        drives.append(drive_letter)
                        print(f"Found removable drive: {drive_letter}")
        except Exception as e:
            print(f"Error detecting drives: {e}")
    
    return drives

def list_all_drives():
    """List all drives and their types."""
    print("All drives:")
    if sys.platform == "win32":
        try:
            import win32file
            drives_list = win32file.GetLogicalDrives()
            for i in range(26):
                if drives_list & (1 << i):
                    drive_letter = f"{chr(65 + i)}:\\"
                    drive_type = win32file.GetDriveType(drive_letter)
                    print(f"  {drive_letter} - Type: {drive_type}")
        except Exception as e:
            print(f"Error listing drives: {e}")

if __name__ == "__main__":
    print("Testing USB drive detection...")
    list_all_drives()
    removable_drives = get_removable_drives()
    print(f"\nRemovable drives found: {removable_drives}")
    
    # Test if we can access any removable drives
    for drive in removable_drives:
        try:
            if os.path.exists(drive):
                files = os.listdir(drive)
                print(f"Contents of {drive}: {len(files)} items")
                if files:
                    print(f"  First few items: {files[:5]}")
            else:
                print(f"Drive {drive} does not exist")
        except Exception as e:
            print(f"Error accessing {drive}: {e}")