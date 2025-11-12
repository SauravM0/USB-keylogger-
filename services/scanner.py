"""
ScannerService for USB malware scanning.
Provides on-mount malware scanning, file enumeration, and integration with ClamAV/YARA.
"""

import os
import hashlib
import threading
import time
from datetime import datetime
from typing import Optional, Callable, Dict, List, Tuple
from dataclasses import dataclass
from pathlib import Path
import json

from storage import Database


@dataclass
class ScanResult:
    """Represents a malware scan result."""
    device_id: int
    path: str
    sha256: str
    size_bytes: int
    engine: str
    verdict: str  # clean, suspicious, infected, error
    rule_name: Optional[str] = None
    quarantine_path: Optional[str] = None
    notes: Optional[Dict] = None


class ScannerService:
    """Service for scanning USB devices for malware."""
    
    def __init__(self, database: Database):
        """
        Initialize scanner service.
        
        Args:
            database: Database instance for storing scan results
        """
        self.db = database
        self._scan_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._scanning = False
        self._scan_queue = []  # Queue of devices to scan
        self._scan_queue_lock = threading.Lock()
        
        # Configuration
        self.max_file_size = 2 * 1024 * 1024 * 1024  # 2GB default
        self.quarantine_enabled = False
        self.quarantine_path = "quarantine"
        self.auto_block_enabled = False
        
        # Engine availability
        self.clamav_available = self._check_clamav()
        self.yara_available = self._check_yara()
        
        # Create quarantine directory if needed
        if self.quarantine_enabled:
            os.makedirs(self.quarantine_path, exist_ok=True)
    
    def _check_clamav(self) -> bool:
        """Check if ClamAV is available."""
        try:
            import pyclamd  # type: ignore
            # Try Unix socket first, then network socket for Windows compatibility
            try:
                pyclamd.ClamdUnixSocket()
            except:
                # Try default network socket (localhost:3310)
                pyclamd.ClamdNetworkSocket()
            return True
        except ImportError:
            return False
        except Exception:
            return False
    
    def _scan_with_clamav(self, file_path: str, device_id: int, sha256_hash: str, file_size: int) -> Optional[ScanResult]:
        """
        Scan a file with ClamAV.
        
        Args:
            file_path: Path to the file
            device_id: USB device ID
            sha256_hash: SHA-256 hash of the file
            file_size: Size of the file in bytes
            
        Returns:
            ScanResult or None if ClamAV is not available
        """
        try:
            import pyclamd  # type: ignore
            
            # Connect to clamd (try Unix socket first, then network socket)
            try:
                cd = pyclamd.ClamdUnixSocket()
            except:
                # Try default network socket (localhost:3310)
                cd = pyclamd.ClamdNetworkSocket()
            
            # Scan the file
            result = cd.scan_file(file_path)
            
            if result:
                # File is infected
                signature = result.get(file_path, ("OK", ""))[1]
                return ScanResult(
                    device_id=device_id,
                    path=file_path,
                    sha256=sha256_hash,
                    size_bytes=file_size,
                    engine="clamav",
                    verdict="infected",
                    rule_name=signature
                )
            else:
                # File is clean
                return ScanResult(
                    device_id=device_id,
                    path=file_path,
                    sha256=sha256_hash,
                    size_bytes=file_size,
                    engine="clamav",
                    verdict="clean"
                )
        except ImportError:
            # pyclamd not available
            return None
        except Exception as e:
            # ClamAV scan failed
            return ScanResult(
                device_id=device_id,
                path=file_path,
                sha256=sha256_hash,
                size_bytes=file_size,
                engine="clamav",
                verdict="error",
                notes={"error": str(e)}
            )
    
    def _check_yara(self) -> bool:
        """Check if YARA is available."""
        try:
            import yara
            # Check if rules directory exists
            rules_path = "rules/yara"
            if os.path.exists(rules_path) and os.listdir(rules_path):
                return True
            return False
        except ImportError:
            return False
        except Exception:
            return False
    
    def start_scan_on_mount(self, device_id: int, mount_point: str) -> None:
        """
        Start scanning a USB device when it's mounted.
        
        Args:
            device_id: USB device ID
            mount_point: Mount point of the USB device
        """
        with self._scan_queue_lock:
            self._scan_queue.append((device_id, mount_point))
        
        # Start scanning thread if not already running
        if not self._scanning:
            self._start_scan_thread()
    
    def _start_scan_thread(self) -> None:
        """Start the background scanning thread."""
        if self._scan_thread and self._scan_thread.is_alive():
            return
        
        self._stop_event.clear()
        self._scan_thread = threading.Thread(target=self._scan_worker, daemon=True)
        self._scan_thread.start()
    
    def _scan_worker(self) -> None:
        """Background worker thread for scanning devices."""
        self._scanning = True
        
        try:
            while not self._stop_event.is_set():
                # Get next device to scan
                device_info = None
                with self._scan_queue_lock:
                    if self._scan_queue:
                        device_info = self._scan_queue.pop(0)
                
                if device_info:
                    device_id, mount_point = device_info
                    try:
                        self._scan_device(device_id, mount_point)
                    except Exception as e:
                        # Log scan error
                        self.db.add_security_event(
                            event_type="scan_error",
                            device_id=device_id,
                            details={"error": str(e), "mount_point": mount_point}
                        )
                else:
                    # No devices to scan, sleep briefly
                    time.sleep(1)
        finally:
            self._scanning = False
    
    def _scan_device(self, device_id: int, mount_point: str) -> None:
        """
        Scan all files on a mounted USB device.
        
        Args:
            device_id: USB device ID
            mount_point: Mount point of the USB device
        """
        print(f"🔍 Starting scan of device {device_id} at {mount_point}")
        
        # Enumerate files
        files_to_scan = self._enumerate_files(mount_point)
        
        # Scan each file
        for file_path in files_to_scan:
            if self._stop_event.is_set():
                break
            
            try:
                self._scan_file(device_id, file_path)
            except Exception as e:
                print(f"Error scanning file {file_path}: {e}")
    
    def _enumerate_files(self, mount_point: str) -> List[str]:
        """
        Enumerate all files in a directory tree.
        
        Args:
            mount_point: Root directory to scan
            
        Returns:
            List of file paths
        """
        files = []
        
        try:
            for root, dirs, filenames in os.walk(mount_point):
                # Skip hidden directories
                dirs[:] = [d for d in dirs if not d.startswith('.')]
                
                for filename in filenames:
                    if filename.startswith('.'):
                        continue
                    
                    file_path = os.path.join(root, filename)
                    
                    # Skip if file is too large
                    try:
                        if os.path.getsize(file_path) > self.max_file_size:
                            continue
                    except OSError:
                        # Skip files we can't access
                        continue
                    
                    files.append(file_path)
        except Exception as e:
            print(f"Error enumerating files in {mount_point}: {e}")
        
        return files
    
    def _scan_file(self, device_id: int, file_path: str) -> None:
        """
        Scan a single file for malware.
        
        Args:
            device_id: USB device ID
            file_path: Path to the file to scan
        """
        # Check if already scanned
        file_stat = Path(file_path).stat()
        file_size = file_stat.st_size
        file_mtime = datetime.fromtimestamp(file_stat.st_mtime).isoformat()
        
        # Compute SHA-256 hash
        sha256_hash = self._compute_sha256(file_path)
        
        # Check if already scanned (cache check)
        # Note: In a real implementation, we would check the database for cached results
        # For now, we'll scan every file
        
        # Try engines in order of preference
        result = None
        
        # Try ClamAV first
        if self.clamav_available and not result:
            result = self._scan_with_clamav(file_path, device_id, sha256_hash, file_size)
        
        # Try YARA if ClamAV not available or didn't give a definitive result
        if self.yara_available and (not result or result.verdict == "clean"):
            yara_result = self._scan_with_yara(file_path, device_id, sha256_hash, file_size)
            if yara_result and yara_result.verdict != "clean":
                result = yara_result
        
        # If no engines available, mark as error
        if not result:
            result = ScanResult(
                device_id=device_id,
                path=file_path,
                sha256=sha256_hash,
                size_bytes=file_size,
                engine="none",
                verdict="error",
                notes={"error": "No scanning engines available"}
            )
        
        # Handle infected files
        if result.verdict == "infected" and self.quarantine_enabled:
            try:
                result.quarantine_path = self._quarantine_file(file_path, sha256_hash)
            except Exception as e:
                result.notes = result.notes or {}
                result.notes["quarantine_error"] = str(e)
        
        # Store result in database
        self.db.add_scan_result(
            device_id=result.device_id,
            path=result.path,
            sha256=result.sha256,
            size_bytes=result.size_bytes,
            engine=result.engine,
            verdict=result.verdict,
            rule_name=result.rule_name,
            quarantine_path=result.quarantine_path,
            notes=result.notes
        )
        
        # Log security events for infected/suspicious files
        if result.verdict in ["infected", "suspicious"]:
            self.db.add_security_event(
                event_type="scan_result",
                device_id=device_id,
                details={
                    "file_path": file_path,
                    "verdict": result.verdict,
                    "engine": result.engine,
                    "rule": result.rule_name,
                    "sha256": sha256_hash
                }
            )
    
    def _compute_sha256(self, file_path: str) -> str:
        """
        Compute SHA-256 hash of a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            SHA-256 hash as hex string
        """
        sha256 = hashlib.sha256()
        try:
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    sha256.update(chunk)
            return sha256.hexdigest()
        except Exception as e:
            print(f"Error computing SHA-256 for {file_path}: {e}")
            return "error"
    
    def _scan_with_yara(self, file_path: str, device_id: int, sha256_hash: str, file_size: int) -> Optional[ScanResult]:
        """
        Scan a file with YARA rules.
        
        Args:
            file_path: Path to the file
            device_id: USB device ID
            sha256_hash: SHA-256 hash of the file
            file_size: Size of the file in bytes
            
        Returns:
            ScanResult or None if YARA is not available
        """
        try:
            import yara
            
            # Load YARA rules
            rules_path = "rules/yara"
            if not os.path.exists(rules_path):
                return None
            
            # Compile all .yar files in the rules directory
            rules_files = [f for f in os.listdir(rules_path) if f.endswith('.yar')]
            if not rules_files:
                return None
            
            # Create a combined ruleset
            combined_rules = {}
            for rule_file in rules_files:
                rule_path = os.path.join(rules_path, rule_file)
                try:
                    rules = yara.compile(filepath=rule_path)
                    # Scan the file
                    matches = rules.match(file_path)
                    if matches:
                        # File matches a rule
                        rule_names = [match.rule for match in matches]
                        return ScanResult(
                            device_id=device_id,
                            path=file_path,
                            sha256=sha256_hash,
                            size_bytes=file_size,
                            engine="yara",
                            verdict="suspicious",  # YARA typically finds suspicious patterns
                            rule_name=", ".join(rule_names)
                        )
                except Exception as e:
                    # Continue with other rule files
                    continue
            
            # No matches found
            return ScanResult(
                device_id=device_id,
                path=file_path,
                sha256=sha256_hash,
                size_bytes=file_size,
                engine="yara",
                verdict="clean"
            )
        except ImportError:
            # YARA not available
            return None
        except Exception as e:
            # YARA scan failed
            return ScanResult(
                device_id=device_id,
                path=file_path,
                sha256=sha256_hash,
                size_bytes=file_size,
                engine="yara",
                verdict="error",
                notes={"error": str(e)}
            )
    
    def _quarantine_file(self, file_path: str, sha256_hash: str) -> str:
        """
        Move an infected file to quarantine.
        
        Args:
            file_path: Path to the infected file
            sha256_hash: SHA-256 hash of the file
            
        Returns:
            Path to the quarantined file
        """
        # Create quarantine directory if it doesn't exist
        os.makedirs(self.quarantine_path, exist_ok=True)
        
        # Generate quarantine filename
        filename = os.path.basename(file_path)
        quarantine_filename = f"{sha256_hash}_{filename}"
        quarantine_file_path = os.path.join(self.quarantine_path, quarantine_filename)
        
        # Move file to quarantine
        os.rename(file_path, quarantine_file_path)
        
        return quarantine_file_path
    
    def stop_scanning(self) -> None:
        """Stop all scanning operations."""
        self._stop_event.set()
        
        if self._scan_thread and self._scan_thread.is_alive():
            self._scan_thread.join(timeout=5)
    
    def is_scanning(self) -> bool:
        """Check if scanning is currently active."""
        return self._scanning
    
    def get_scan_status(self, device_id: int) -> Dict:
        """
        Get scan status for a device.
        
        Args:
            device_id: USB device ID
            
        Returns:
            Dictionary with scan status information
        """
        summary = self.db.get_scan_summary(device_id)
        return {
            "device_id": device_id,
            "scanning": self._scanning,
            "summary": summary
        }
    
    def manual_scan(self, device_id: int, mount_point: str) -> None:
        """
        Manually trigger a scan of a device.
        
        Args:
            device_id: USB device ID
            mount_point: Mount point of the USB device
        """
        # Add to scan queue
        with self._scan_queue_lock:
            self._scan_queue.append((device_id, mount_point))
        
        # Start scanning thread if not already running
        self._start_scan_thread()