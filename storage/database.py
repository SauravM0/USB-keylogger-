"""
Database module for SQLite storage.
Handles sessions, keystrokes, and clipboard events with encryption support.
"""

import sqlite3
import os
import threading
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Session:
    """Represents a capture session."""
    id: Optional[int]
    start_time: datetime
    end_time: Optional[datetime]
    keystroke_count: int
    is_active: bool
    notes: str = ""


@dataclass
class Keystroke:
    """Represents a single keystroke event."""
    id: Optional[int]
    session_id: int
    timestamp: datetime
    key: str
    app_name: str
    window_title: str
    is_encrypted: bool = False


@dataclass
class ClipboardEvent:
    """Represents a clipboard capture event."""
    id: Optional[int]
    session_id: int
    timestamp: datetime
    content: str
    is_encrypted: bool = False


class Database:
    """Manages SQLite database operations."""
    
    def __init__(self, db_path: str = "keystroke_data.db"):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.conn: sqlite3.Connection  # This will be initialized in _initialize_schema
        self._lock = threading.Lock()  # Thread safety for database operations
        self._initialize_schema()
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection, ensuring it exists."""
        if not hasattr(self, 'conn'):
            raise RuntimeError("Database connection is not initialized")
        return self.conn
    
    def _initialize_schema(self) -> None:
        """Create database schema if it doesn't exist."""
        # Allow cross-thread access for keystroke capture from different thread
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        
        cursor = self.conn.cursor()
        
        # Sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                start_time TEXT NOT NULL,
                end_time TEXT,
                keystroke_count INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1,
                notes TEXT DEFAULT ''
            )
        ''')
        
        # Keystrokes table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS keystrokes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                timestamp TEXT NOT NULL,
                key TEXT NOT NULL,
                app_name TEXT DEFAULT '',
                window_title TEXT DEFAULT '',
                is_encrypted INTEGER DEFAULT 0,
                FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
            )
        ''')
        
        # Clipboard events table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS clipboard_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                timestamp TEXT NOT NULL,
                content TEXT NOT NULL,
                is_encrypted INTEGER DEFAULT 0,
                FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
            )
        ''')
        
        # Metadata table for encryption salt and other config
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        ''')
        
        # System sessions table (login/logout tracking)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                user TEXT NOT NULL,
                source TEXT NOT NULL,
                host TEXT,
                lock_state TEXT,
                session_id_external TEXT
            )
        ''')
        
        # System session events table (login, logout, lock, unlock)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_session_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                system_session_id INTEGER,
                ts TEXT NOT NULL,
                event TEXT NOT NULL,
                raw_metadata TEXT,
                FOREIGN KEY (system_session_id) REFERENCES system_sessions(id) ON DELETE CASCADE
            )
        ''')
        
        # USB devices table (as per requirements)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS usb_devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                serial TEXT,
                vendor_id TEXT,
                product_id TEXT,
                name TEXT NOT NULL,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL
            )
        ''')
        
        # USB file events table (as per requirements)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS usb_file_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id INTEGER NOT NULL,
                ts TEXT NOT NULL,
                op TEXT NOT NULL,  -- ENUM[read,write,create,rename,delete]
                path TEXT,
                filename TEXT,
                size_bytes INTEGER,
                process TEXT,
                user TEXT,
                FOREIGN KEY (device_id) REFERENCES usb_devices(id) ON DELETE CASCADE
            )
        ''')
        
        # Devices table (existing table for backward compatibility)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                bus TEXT NOT NULL,
                vendor_id TEXT,
                product_id TEXT,
                serial TEXT,
                name TEXT NOT NULL,
                class TEXT,
                subclass TEXT
            )
        ''')
        
        # Device events table (existing table for backward compatibility)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS device_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id INTEGER NOT NULL,
                ts TEXT NOT NULL,
                event TEXT NOT NULL,
                mount_point TEXT,
                fs_type TEXT,
                raw_metadata TEXT,
                FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
            )
        ''')
        
        # USB data transfers table (existing table for backward compatibility)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS usb_data_transfers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id INTEGER NOT NULL,
                ts TEXT NOT NULL,
                transfer_type TEXT NOT NULL,  -- read/write
                endpoint_address INTEGER,
                data_size INTEGER,
                data_preview TEXT,
                file_path TEXT,
                operation_type TEXT,  -- create, read, write, delete, etc.
                raw_metadata TEXT,
                FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
            )
        ''')
        
        # Config table (key-value store for app settings)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS config (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        ''')
        
        # Audit table (for tracking app actions)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                action TEXT NOT NULL,
                actor TEXT NOT NULL,
                details TEXT
            )
        ''')
        
        # Create indexes for better query performance
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_keystrokes_session 
            ON keystrokes(session_id)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_keystrokes_timestamp 
            ON keystrokes(timestamp)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_clipboard_session 
            ON clipboard_events(session_id)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_system_session_events_ts
            ON system_session_events(ts)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_system_session_events_user
            ON system_sessions(user)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_device_events_ts
            ON device_events(ts)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_device_events_device
            ON device_events(device_id)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_devices_bus
            ON devices(bus)
        ''')
        
        # Create indexes for USB monitoring tables (as per requirements)
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_usb_file_events_device_ts
            ON usb_file_events(device_id, ts)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_usb_file_events_op
            ON usb_file_events(op)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_usb_file_events_filename
            ON usb_file_events(filename)
        ''')
        
        # Create new tables for malware scanning and security events
        # usb_scan_results table for malware scan results
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS usb_scan_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id INTEGER NOT NULL,
                ts TEXT NOT NULL,
                path TEXT,
                sha256 TEXT,
                size_bytes INTEGER,
                engine TEXT,
                verdict TEXT NOT NULL,  -- ENUM[clean,suspicious,infected,error]
                rule_name TEXT,
                quarantine_path TEXT,
                notes TEXT,  -- JSON data stored as TEXT
                FOREIGN KEY (device_id) REFERENCES usb_devices(id) ON DELETE CASCADE
            )
        ''')
        
        # security_events table for HID alerts and other security events
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS security_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                type TEXT NOT NULL,  -- ENUM[hid_alert,auto_block,scan_error]
                device_id INTEGER NOT NULL,
                details TEXT,  -- JSON data stored as TEXT
                FOREIGN KEY (device_id) REFERENCES usb_devices(id) ON DELETE CASCADE
            )
        ''')
        
        # Create indexes for the new tables
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_usb_scan_results_device_ts
            ON usb_scan_results(device_id, ts)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_usb_scan_results_verdict
            ON usb_scan_results(verdict)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_usb_scan_results_sha256
            ON usb_scan_results(sha256)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_security_events_device_ts
            ON security_events(device_id, ts)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_security_events_type
            ON security_events(type)
        ''')
        
        self.conn.commit()
    
    def _get_cursor(self) -> sqlite3.Cursor:
        """Get database cursor, ensuring connection exists."""
        if self.conn is None:
            raise RuntimeError("Database connection is not initialized")
        return self.conn.cursor()
    
    def create_session(self, notes: str = "") -> int:
        """
        Create a new capture session.
        
        Args:
            notes: Optional notes for the session
            
        Returns:
            Session ID
        """
        cursor = self._get_cursor()
        cursor.execute('''
            INSERT INTO sessions (start_time, notes)
            VALUES (?, ?)
        ''', (datetime.now().isoformat(), notes))
        self.conn.commit()
        return cursor.lastrowid if cursor.lastrowid is not None else 0
    
    def end_session(self, session_id: int) -> None:
        """
        End an active session.
        
        Args:
            session_id: ID of session to end
        """
        cursor = self._get_cursor()
        cursor.execute('''
            UPDATE sessions
            SET end_time = ?, is_active = 0
            WHERE id = ?
        ''', (datetime.now().isoformat(), session_id))
        self.conn.commit()
    
    def add_keystroke(self, session_id: int, key: str, app_name: str = "",
                      window_title: str = "", is_encrypted: bool = False) -> None:
        """
        Add a keystroke event.
        
        Args:
            session_id: Associated session ID
            key: Key that was pressed (may be encrypted)
            app_name: Name of active application
            window_title: Title of active window
            is_encrypted: Whether the key is encrypted
        """
        with self._lock:  # Thread-safe database write
            cursor = self._get_cursor()
            cursor.execute('''
                INSERT INTO keystrokes (session_id, timestamp, key, app_name, window_title, is_encrypted)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (session_id, datetime.now().isoformat(), key, app_name, window_title, int(is_encrypted)))
            
            # Update session keystroke count
            cursor.execute('''
                UPDATE sessions
                SET keystroke_count = keystroke_count + 1
                WHERE id = ?
            ''', (session_id,))
            
            self.conn.commit()
    
    def add_clipboard_event(self, session_id: int, content: str, 
                           is_encrypted: bool = False) -> None:
        """
        Add a clipboard capture event.
        
        Args:
            session_id: Associated session ID
            content: Clipboard content (may be encrypted)
            is_encrypted: Whether the content is encrypted
        """
        with self._lock:  # Thread-safe database write
            cursor = self._get_cursor()
            cursor.execute('''
                INSERT INTO clipboard_events (session_id, timestamp, content, is_encrypted)
                VALUES (?, ?, ?, ?)
            ''', (session_id, datetime.now().isoformat(), content, int(is_encrypted)))
            self.conn.commit()
    
    def get_active_session(self) -> Optional[Session]:
        """
        Get the currently active session.
        
        Returns:
            Active Session object or None
        """
        cursor = self._get_cursor()
        cursor.execute('''
            SELECT * FROM sessions
            WHERE is_active = 1
            ORDER BY start_time DESC
            LIMIT 1
        ''')
        row = cursor.fetchone()
        
        if row:
            return Session(
                id=row['id'],
                start_time=datetime.fromisoformat(row['start_time']),
                end_time=datetime.fromisoformat(row['end_time']) if row['end_time'] else None,
                keystroke_count=row['keystroke_count'],
                is_active=bool(row['is_active']),
                notes=row['notes']
            )
        return None
    
    def get_all_sessions(self, limit: int = 100) -> List[Session]:
        """
        Get all sessions.
        
        Args:
            limit: Maximum number of sessions to return
            
        Returns:
            List of Session objects
        """
        cursor = self._get_cursor()
        cursor.execute('''
            SELECT * FROM sessions
            ORDER BY start_time DESC
            LIMIT ?
        ''', (limit,))
        
        sessions = []
        for row in cursor.fetchall():
            sessions.append(Session(
                id=row['id'],
                start_time=datetime.fromisoformat(row['start_time']),
                end_time=datetime.fromisoformat(row['end_time']) if row['end_time'] else None,
                keystroke_count=row['keystroke_count'],
                is_active=bool(row['is_active']),
                notes=row['notes']
            ))
        
        return sessions
    
    def get_keystrokes_for_session(self, session_id: int) -> List[Keystroke]:
        """
        Get all keystrokes for a session.
        
        Args:
            session_id: Session ID
            
        Returns:
            List of Keystroke objects
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM keystrokes
            WHERE session_id = ?
            ORDER BY timestamp
        ''', (session_id,))
        
        keystrokes = []
        for row in cursor.fetchall():
            keystrokes.append(Keystroke(
                id=row['id'],
                session_id=row['session_id'],
                timestamp=datetime.fromisoformat(row['timestamp']),
                key=row['key'],
                app_name=row['app_name'],
                window_title=row['window_title'],
                is_encrypted=bool(row['is_encrypted'])
            ))
        
        return keystrokes
    
    def get_recent_keystrokes(self, limit: int = 100) -> List[Keystroke]:
        """
        Get recent keystrokes across all sessions.
        
        Args:
            limit: Maximum number of keystrokes
            
        Returns:
            List of Keystroke objects
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM keystrokes
            ORDER BY timestamp DESC
            LIMIT ?
        ''', (limit,))
        
        keystrokes = []
        for row in cursor.fetchall():
            keystrokes.append(Keystroke(
                id=row['id'],
                session_id=row['session_id'],
                timestamp=datetime.fromisoformat(row['timestamp']),
                key=row['key'],
                app_name=row['app_name'],
                window_title=row['window_title'],
                is_encrypted=bool(row['is_encrypted'])
            ))
        
        return keystrokes
    
    def purge_old_data(self, days: int) -> Tuple[int, int]:
        """
        Delete data older than specified days.
        
        Args:
            days: Number of days to retain
            
        Returns:
            Tuple of (sessions_deleted, keystrokes_deleted)
        """
        cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
        cursor = self.conn.cursor()
        
        # Get count of keystrokes to be deleted
        cursor.execute('''
            SELECT COUNT(*) FROM keystrokes k
            JOIN sessions s ON k.session_id = s.id
            WHERE s.start_time < ?
        ''', (cutoff_date,))
        keystrokes_deleted = cursor.fetchone()[0]
        
        # Delete old sessions (CASCADE will delete keystrokes)
        cursor.execute('''
            DELETE FROM sessions
            WHERE start_time < ?
        ''', (cutoff_date,))
        sessions_deleted = cursor.rowcount
        
        self.conn.commit()
        return sessions_deleted, keystrokes_deleted
    
    def get_metadata(self, key: str) -> Optional[str]:
        """
        Get metadata value.
        
        Args:
            key: Metadata key
            
        Returns:
            Metadata value or None
        """
        cursor = self._get_cursor()
        cursor.execute('SELECT value FROM metadata WHERE key = ?', (key,))
        row = cursor.fetchone()
        return row['value'] if row else None
    
    def set_metadata(self, key: str, value: str) -> None:
        """
        Set metadata value.
        
        Args:
            key: Metadata key
            value: Metadata value
        """
        cursor = self._get_cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO metadata (key, value)
            VALUES (?, ?)
        ''', (key, value))
        self.conn.commit()
    
    def panic_delete(self) -> bool:
        """
        Securely delete all data and the database file.
        
        Returns:
            True if successful
        """
        try:
            # Close connection
            if hasattr(self, 'conn') and self.conn:
                self.conn.close()
                delattr(self, 'conn')
            
            # Delete database file
            if os.path.exists(self.db_path):
                # Overwrite with random data first (basic secure delete)
                file_size = os.path.getsize(self.db_path)
                with open(self.db_path, 'wb') as f:
                    f.write(os.urandom(file_size))
                
                # Delete the file
                os.remove(self.db_path)
            
            # Delete any journal files
            journal_path = self.db_path + '-journal'
            if os.path.exists(journal_path):
                os.remove(journal_path)
            
            return True
        except Exception as e:
            print(f"Panic delete failed: {e}")
            return False
    
    def get_statistics(self) -> Dict:
        """
        Get database statistics.
        
        Returns:
            Dictionary with various statistics
        """
        cursor = self._get_cursor()
        
        stats = {}
        
        # Total sessions
        cursor.execute('SELECT COUNT(*) FROM sessions')
        stats['total_sessions'] = cursor.fetchone()[0]
        
        # Active sessions
        cursor.execute('SELECT COUNT(*) FROM sessions WHERE is_active = 1')
        stats['active_sessions'] = cursor.fetchone()[0]
        
        # Total keystrokes
        cursor.execute('SELECT COUNT(*) FROM keystrokes')
        stats['total_keystrokes'] = cursor.fetchone()[0]
        
        # Total clipboard events
        cursor.execute('SELECT COUNT(*) FROM clipboard_events')
        stats['total_clipboard_events'] = cursor.fetchone()[0]
        
        # Database size
        if os.path.exists(self.db_path):
            stats['db_size_bytes'] = os.path.getsize(self.db_path)
        else:
            stats['db_size_bytes'] = 0
        
        return stats
    
    def export_to_csv(self, output_path: str) -> None:
        """
        Export keystrokes to CSV file.
        
        Args:
            output_path: Path to output CSV file
        """
        import csv
        
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT 
                k.timestamp,
                k.key,
                k.app_name,
                k.window_title,
                s.id as session_id,
                s.start_time as session_start
            FROM keystrokes k
            JOIN sessions s ON k.session_id = s.id
            ORDER BY k.timestamp
        ''')
        
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['Timestamp', 'Key', 'App Name', 'Window Title', 
                           'Session ID', 'Session Start'])
            
            for row in cursor.fetchall():
                writer.writerow([
                    row['timestamp'],
                    row['key'],
                    row['app_name'],
                    row['window_title'],
                    row['session_id'],
                    row['session_start']
                ])
    
    def add_system_session_event(self, user: str, event_type: str, source: str,
                                  host: Optional[str] = None, session_id_external: Optional[str] = None,
                                  raw_metadata: Optional[Dict] = None) -> int:
        """
        Add a system session event (login, logout, lock, unlock).
        
        Args:
            user: Username
            event_type: Event type (login, logout, lock, unlock)
            source: Session source (console, rdp, ssh, etc.)
            host: Remote host if applicable
            session_id_external: External session ID
            raw_metadata: Additional metadata
            
        Returns:
            Event ID
        """
        import json
        
        cursor = self._get_cursor()
        
        # For login events, create or update system_session
        system_session_id = None
        if event_type == 'login':
            cursor.execute('''
                INSERT INTO system_sessions (started_at, user, source, host, session_id_external)
                VALUES (?, ?, ?, ?, ?)
            ''', (datetime.now().isoformat(), user, source, host, session_id_external))
            system_session_id = cursor.lastrowid
        elif event_type == 'logout':
            # Find matching open session
            cursor.execute('''
                SELECT id FROM system_sessions
                WHERE user = ? AND ended_at IS NULL
                ORDER BY started_at DESC LIMIT 1
            ''', (user,))
            row = cursor.fetchone()
            if row:
                system_session_id = row[0]
                cursor.execute('''
                    UPDATE system_sessions SET ended_at = ? WHERE id = ?
                ''', (datetime.now().isoformat(), system_session_id))
        
        # Add event
        cursor.execute('''
            INSERT INTO system_session_events (system_session_id, ts, event, raw_metadata)
            VALUES (?, ?, ?, ?)
        ''', (system_session_id, datetime.now().isoformat(), event_type, 
              json.dumps(raw_metadata) if raw_metadata else None))
        
        self.conn.commit()
        return cursor.lastrowid if cursor.lastrowid is not None else 0
    
    def get_system_session_events(self, limit: int = 100) -> List[Dict]:
        """
        Get recent system session events.
        
        Args:
            limit: Maximum number of events to return
            
        Returns:
            List of event dictionaries
        """
        import json
        
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT sse.*, ss.user, ss.source, ss.host
            FROM system_session_events sse
            LEFT JOIN system_sessions ss ON sse.system_session_id = ss.id
            ORDER BY sse.ts DESC
            LIMIT ?
        ''', (limit,))
        
        events = []
        for row in cursor.fetchall():
            event = dict(row)
            if event.get('raw_metadata'):
                try:
                    event['raw_metadata'] = json.loads(event['raw_metadata'])
                except json.JSONDecodeError:
                    pass
            events.append(event)
        
        return events
    
    def add_or_update_device(self, bus: str, vendor_id: Optional[str], product_id: Optional[str],
                             serial: Optional[str], name: str, device_class: Optional[str] = None,
                             device_subclass: Optional[str] = None) -> int:
        """
        Add or update a device record.
        
        Args:
            bus: Device bus type (usb, bluetooth, etc.)
            vendor_id: Vendor ID
            product_id: Product ID
            serial: Serial number
            name: Device name
            device_class: Device class
            device_subclass: Device subclass
            
        Returns:
            Device ID
        """
        cursor = self._get_cursor()
        
        # Try to find existing device
        cursor.execute('''
            SELECT id FROM devices
            WHERE bus = ? AND vendor_id = ? AND product_id = ? AND serial = ?
        ''', (bus, vendor_id, product_id, serial))
        
        row = cursor.fetchone()
        if row:
            # Update last_seen
            device_id = row[0]
            cursor.execute('''
                UPDATE devices SET last_seen = ?, name = ?
                WHERE id = ?
            ''', (datetime.now().isoformat(), name, device_id))
        else:
            # Insert new device
            cursor.execute('''
                INSERT INTO devices (first_seen, last_seen, bus, vendor_id, product_id, 
                                    serial, name, class, subclass)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (datetime.now().isoformat(), datetime.now().isoformat(), bus, 
                  vendor_id, product_id, serial, name, device_class, device_subclass))
            device_id = cursor.lastrowid
        
        self.conn.commit()
        return device_id if device_id is not None else 0
    
    def add_device_event(self, device_id: int, event_type: str, mount_point: Optional[str] = None,
                        fs_type: Optional[str] = None, raw_metadata: Optional[Dict] = None) -> int:
        """
        Add a device event (attach, detach, mount, unmount).
        
        Args:
            device_id: Device ID
            event_type: Event type
            mount_point: Mount point if applicable
            fs_type: Filesystem type if applicable
            raw_metadata: Additional metadata
            
        Returns:
            Event ID
        """
        import json
        
        cursor = self._get_cursor()
        cursor.execute('''
            INSERT INTO device_events (device_id, ts, event, mount_point, fs_type, raw_metadata)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (device_id, datetime.now().isoformat(), event_type, mount_point, fs_type,
              json.dumps(raw_metadata) if raw_metadata else None))
        
        event_id = cursor.lastrowid
        self.conn.commit()
        return event_id if event_id is not None else 0
    
    def get_device_events(self, limit: int = 100) -> List[Dict]:
        """
        Get recent device events.
        
        Args:
            limit: Maximum number of events to return
            
        Returns:
            List of event dictionaries
        """
        import json
        
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT de.*, d.name, d.bus, d.vendor_id, d.product_id
            FROM device_events de
            JOIN devices d ON de.device_id = d.id
            ORDER BY de.ts DESC
            LIMIT ?
        ''', (limit,))
        
        events = []
        for row in cursor.fetchall():
            event = dict(row)
            if event.get('raw_metadata'):
                try:
                    event['raw_metadata'] = json.loads(event['raw_metadata'])
                except json.JSONDecodeError:
                    pass
            events.append(event)
        
        return events
    
    def get_all_devices(self) -> List[Dict]:
        """
        Get all known devices.
        
        Returns:
            List of device dictionaries
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT d.*, COUNT(de.id) as event_count
            FROM devices d
            LEFT JOIN device_events de ON d.id = de.device_id
            GROUP BY d.id
            ORDER BY d.last_seen DESC
        ''')
        
        devices = []
        for row in cursor.fetchall():
            devices.append(dict(row))
        
        return devices
    
    def get_timeline_events(self, limit: int = 100) -> List[Dict]:
        """
        Get unified timeline of all events (keystrokes, sessions, devices).
        
        Args:
            limit: Maximum number of events to return
            
        Returns:
            List of event dictionaries with 'type' and 'timestamp' keys
        """
        import json
        
        cursor = self.conn.cursor()
        
        # Union query to get all events
        cursor.execute('''
            SELECT 'session' as type, ts as timestamp, event, user, NULL as device_name
            FROM system_session_events sse
            LEFT JOIN system_sessions ss ON sse.system_session_id = ss.id
            
            UNION ALL
            
            SELECT 'device' as type, ts as timestamp, event, NULL as user, d.name as device_name
            FROM device_events de
            JOIN devices d ON de.device_id = d.id
            
            ORDER BY timestamp DESC
            LIMIT ?
        ''', (limit,))
        
        events = []
        for row in cursor.fetchall():
            events.append(dict(row))
        
        return events
    
    def add_usb_data_transfer(self, device_id: int, transfer_type: str, 
                             endpoint_address: Optional[int] = None, data_size: Optional[int] = None,
                             data_preview: Optional[str] = None, file_path: Optional[str] = None,
                             operation_type: Optional[str] = None, raw_metadata: Optional[Dict] = None) -> int:
        """
        Add a USB data transfer event.
        
        Args:
            device_id: Device ID
            transfer_type: Type of transfer (read/write)
            endpoint_address: USB endpoint address
            data_size: Size of data transferred
            data_preview: Preview of data (hex)
            file_path: File path for file operations
            operation_type: Type of file operation (create, read, write, delete, etc.)
            raw_metadata: Additional metadata
            
        Returns:
            Transfer ID
        """
        import json
        
        cursor = self._get_cursor()
        cursor.execute('''
            INSERT INTO usb_data_transfers (device_id, ts, transfer_type, endpoint_address, 
                                          data_size, data_preview, file_path, operation_type, raw_metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (device_id, datetime.now().isoformat(), transfer_type, endpoint_address, 
              data_size, data_preview, file_path, operation_type, json.dumps(raw_metadata) if raw_metadata else None))
        
        transfer_id = cursor.lastrowid
        self.conn.commit()
        return transfer_id if transfer_id is not None else 0
    
    def get_usb_data_transfers(self, limit: int = 100) -> List[Dict]:
        """
        Get recent USB data transfers.
        
        Args:
            limit: Maximum number of transfers to return
            
        Returns:
            List of transfer dictionaries
        """
        import json
        
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT udt.*, d.name, d.bus, d.vendor_id, d.product_id
            FROM usb_data_transfers udt
            JOIN devices d ON udt.device_id = d.id
            ORDER BY udt.ts DESC
            LIMIT ?
        ''', (limit,))
        
        transfers = []
        for row in cursor.fetchall():
            transfer = dict(row)
            if transfer.get('raw_metadata'):
                try:
                    transfer['raw_metadata'] = json.loads(transfer['raw_metadata'])
                except json.JSONDecodeError:
                    pass
            transfers.append(transfer)
        
        return transfers
    
    def get_usb_transfers_for_device(self, device_id: int, limit: int = 100) -> List[Dict]:
        """
        Get USB data transfers for a specific device.
        
        Args:
            device_id: Device ID
            limit: Maximum number of transfers to return
            
        Returns:
            List of transfer dictionaries
        """
        import json
        
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM usb_data_transfers
            WHERE device_id = ?
            ORDER BY ts DESC
            LIMIT ?
        ''', (device_id, limit))
        
        transfers = []
        for row in cursor.fetchall():
            transfer = dict(row)
            if transfer.get('raw_metadata'):
                try:
                    transfer['raw_metadata'] = json.loads(transfer['raw_metadata'])
                except json.JSONDecodeError:
                    pass
            transfers.append(transfer)
        
        return transfers
    
    def add_audit_log(self, action: str, actor: str, details: Optional[Dict] = None) -> int:
        """
        Add an audit log entry.
        
        Args:
            action: Action performed
            actor: Who performed the action
            details: Additional details
            
        Returns:
            Audit log ID
        """
        import json
        
        cursor = self._get_cursor()
        cursor.execute('''
            INSERT INTO audit (ts, action, actor, details)
            VALUES (?, ?, ?, ?)
        ''', (datetime.now().isoformat(), action, actor,
              json.dumps(details) if details else None))
        
        audit_id = cursor.lastrowid
        self.conn.commit()
        return audit_id if audit_id is not None else 0
    
    def get_config_value(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """
        Get a configuration value.
        
        Args:
            key: Configuration key
            default: Default value if not found
            
        Returns:
            Configuration value or default
        """
        cursor = self.conn.cursor()
        cursor.execute('SELECT value FROM config WHERE key = ?', (key,))
        row = cursor.fetchone()
        return row['value'] if row else default
    
    def set_config_value(self, key: str, value: str) -> None:
        """
        Set a configuration value.
        
        Args:
            key: Configuration key
            value: Configuration value
        """
        with self._lock:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO config (key, value)
                VALUES (?, ?)
            ''', (key, value))
            self.conn.commit()
    
    def add_usb_device(self, serial: Optional[str], vendor_id: Optional[str], 
                      product_id: Optional[str], name: str) -> int:
        """
        Add a USB device to the database.
        
        Args:
            serial: Device serial number
            vendor_id: Vendor ID
            product_id: Product ID
            name: Device name
            
        Returns:
            Device ID
        """
        cursor = self._get_cursor()
        cursor.execute('''
            INSERT INTO usb_devices (serial, vendor_id, product_id, name, first_seen, last_seen)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (serial, vendor_id, product_id, name, 
              datetime.now().isoformat(), datetime.now().isoformat()))
        
        device_id = cursor.lastrowid
        self.conn.commit()
        return device_id if device_id is not None else 0
    
    def update_usb_device_last_seen(self, device_id: int) -> None:
        """
        Update the last_seen timestamp for a USB device.
        
        Args:
            device_id: USB device ID
        """
        with self._lock:
            cursor = self.conn.cursor()
            cursor.execute('''
                UPDATE usb_devices SET last_seen = ? WHERE id = ?
            ''', (datetime.now().isoformat(), device_id))
            self.conn.commit()
    
    def get_or_create_usb_device(self, serial: Optional[str], vendor_id: Optional[str], 
                                product_id: Optional[str], name: str) -> int:
        """
        Get existing USB device or create new one.
        
        Args:
            serial: Device serial number
            vendor_id: Vendor ID
            product_id: Product ID
            name: Device name
            
        Returns:
            Device ID
        """
        cursor = self.conn.cursor()
        
        # Try to find existing device
        if serial:
            cursor.execute('''
                SELECT id FROM usb_devices WHERE serial = ?
            ''', (serial,))
        elif vendor_id and product_id:
            cursor.execute('''
                SELECT id FROM usb_devices WHERE vendor_id = ? AND product_id = ?
            ''', (vendor_id, product_id))
        else:
            cursor.execute('''
                SELECT id FROM usb_devices WHERE name = ?
            ''', (name,))
        
        row = cursor.fetchone()
        if row:
            device_id = row[0]
            self.update_usb_device_last_seen(device_id)
            return device_id
        else:
            return self.add_usb_device(serial, vendor_id, product_id, name)
    
    def add_usb_file_event(self, device_id: int, op: str, path: Optional[str] = None,
                          filename: Optional[str] = None, size_bytes: Optional[int] = None,
                          process: Optional[str] = None, user: Optional[str] = None) -> int:
        """
        Add a USB file event to the database.
        
        Args:
            device_id: USB device ID
            op: Operation type (read, write, create, rename, delete)
            path: File path
            filename: File name
            size_bytes: File size in bytes
            process: Process name
            user: User name
            
        Returns:
            Event ID
        """
        cursor = self._get_cursor()
        cursor.execute('''
            INSERT INTO usb_file_events (device_id, ts, op, path, filename, size_bytes, process, user)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (device_id, datetime.now().isoformat(), op, path, filename, size_bytes, process, user))
        
        event_id = cursor.lastrowid
        self.conn.commit()
        return event_id if event_id is not None else 0
    
    def get_usb_devices(self) -> List[Dict]:
        """
        Get all USB devices with event counts.
        
        Returns:
            List of device dictionaries
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT d.*, COUNT(e.id) as event_count
            FROM usb_devices d
            LEFT JOIN usb_file_events e ON d.id = e.device_id
            GROUP BY d.id
            ORDER BY d.last_seen DESC
        ''')
        
        devices = []
        for row in cursor.fetchall():
            devices.append(dict(row))
        
        return devices
    
    def get_usb_file_events(self, device_id: Optional[int] = None, op: Optional[str] = None,
                           q: Optional[str] = None, from_ts: Optional[str] = None,
                           to_ts: Optional[str] = None, page: int = 1, limit: int = 50) -> List[Dict]:
        """
        Get USB file events with filtering and pagination.
        
        Args:
            device_id: Filter by device ID
            op: Filter by operation type
            q: Search query for path/filename
            from_ts: Filter from timestamp
            to_ts: Filter to timestamp
            page: Page number (1-based)
            limit: Number of records per page
            
        Returns:
            List of event dictionaries
        """
        cursor = self.conn.cursor()
        
        # Build query
        query = '''
            SELECT e.*, d.name as device_name, d.vendor_id, d.product_id
            FROM usb_file_events e
            JOIN usb_devices d ON e.device_id = d.id
        '''
        
        conditions = []
        params = []
        
        if device_id:
            conditions.append('e.device_id = ?')
            params.append(device_id)
        
        if op:
            conditions.append('e.op = ?')
            params.append(op)
        
        if q:
            conditions.append('(e.path LIKE ? OR e.filename LIKE ?)')
            params.extend([f'%{q}%', f'%{q}%'])
        
        if from_ts:
            conditions.append('e.ts >= ?')
            params.append(from_ts)
        
        if to_ts:
            conditions.append('e.ts <= ?')
            params.append(to_ts)
        
        if conditions:
            query += ' WHERE ' + ' AND '.join(conditions)
        
        query += ' ORDER BY e.ts DESC LIMIT ? OFFSET ?'
        params.extend([limit, (page - 1) * limit])
        
        cursor.execute(query, params)
        
        events = []
        for row in cursor.fetchall():
            events.append(dict(row))
        
        return events
    
    def get_usb_file_events_count(self, device_id: Optional[int] = None, op: Optional[str] = None,
                                 q: Optional[str] = None, from_ts: Optional[str] = None,
                                 to_ts: Optional[str] = None) -> int:
        """
        Get count of USB file events with filtering.
        
        Args:
            device_id: Filter by device ID
            op: Filter by operation type
            q: Search query for path/filename
            from_ts: Filter from timestamp
            to_ts: Filter to timestamp
            
        Returns:
            Count of events
        """
        cursor = self.conn.cursor()
        
        query = 'SELECT COUNT(*) FROM usb_file_events e'
        conditions = []
        params = []
        
        if device_id or op or q or from_ts or to_ts:
            query += ' JOIN usb_devices d ON e.device_id = d.id'
        
        if device_id:
            conditions.append('e.device_id = ?')
            params.append(device_id)
        
        if op:
            conditions.append('e.op = ?')
            params.append(op)
        
        if q:
            conditions.append('(e.path LIKE ? OR e.filename LIKE ?)')
            params.extend([f'%{q}%', f'%{q}%'])
        
        if from_ts:
            conditions.append('e.ts >= ?')
            params.append(from_ts)
        
        if to_ts:
            conditions.append('e.ts <= ?')
            params.append(to_ts)
        
        if conditions:
            query += ' WHERE ' + ' AND '.join(conditions)
        
        cursor.execute(query, params)
        return cursor.fetchone()[0]
    
    def export_usb_file_events(self, device_id: Optional[int] = None, from_ts: Optional[str] = None,
                              to_ts: Optional[str] = None, op: Optional[str] = None, 
                              format_type: str = 'csv') -> str:
        """
        Export USB file events to CSV or JSON.
        
        Args:
            device_id: Filter by device ID
            from_ts: Filter from timestamp
            to_ts: Filter to timestamp
            op: Filter by operation type
            format_type: Export format ('csv' or 'json')
            
        Returns:
            Exported data as string
        """
        cursor = self.conn.cursor()
        
        # Build query
        query = '''
            SELECT e.ts, d.name as device_name, d.vendor_id, d.product_id, 
                   e.op, e.path, e.filename, e.size_bytes, e.process, e.user
            FROM usb_file_events e
            JOIN usb_devices d ON e.device_id = d.id
        '''
        
        conditions = []
        params = []
        
        if device_id:
            conditions.append('e.device_id = ?')
            params.append(device_id)
        
        if op:
            conditions.append('e.op = ?')
            params.append(op)
        
        if from_ts:
            conditions.append('e.ts >= ?')
            params.append(from_ts)
        
        if to_ts:
            conditions.append('e.ts <= ?')
            params.append(to_ts)
        
        if conditions:
            query += ' WHERE ' + ' AND '.join(conditions)
        
        query += ' ORDER BY e.ts ASC'
        
        cursor.execute(query, params)
        
        if format_type == 'csv':
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(['Timestamp', 'Device', 'Vendor ID', 'Product ID', 'Operation', 
                           'Path', 'Filename', 'Size (bytes)', 'Process', 'User'])
            
            for row in cursor.fetchall():
                writer.writerow(row)
            
            return output.getvalue()
        else:  # JSON
            import json
            
            events = []
            for row in cursor.fetchall():
                events.append({
                    'timestamp': row[0],
                    'device': {
                        'name': row[1],
                        'vendor_id': row[2],
                        'product_id': row[3]
                    },
                    'operation': row[4],
                    'path': row[5],
                    'filename': row[6],
                    'size_bytes': row[7],
                    'process': row[8],
                    'user': row[9]
                })
            
            return json.dumps(events, indent=2)
    
    def close(self) -> None:
        """Close database connection."""
        if hasattr(self, 'conn'):
            self.conn.close()
            delattr(self, 'conn')
    
    def export_usb_transfers_to_csv(self, output_path: str) -> None:
        """
        Export USB data transfers to CSV file.
        
        Args:
            output_path: Path to output CSV file
        """
        import csv
        
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT 
                udt.ts as timestamp,
                d.name as device_name,
                d.vendor_id,
                d.product_id,
                udt.transfer_type,
                udt.operation_type,
                udt.file_path,
                udt.endpoint_address,
                udt.data_size,
                udt.data_preview
            FROM usb_data_transfers udt
            JOIN devices d ON udt.device_id = d.id
            ORDER BY udt.ts
        ''')
        
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['Timestamp', 'Device', 'Vendor ID', 'Product ID', 
                           'Transfer Type', 'Operation Type', 'File Path', 'Endpoint', 'Size', 'Data Preview'])
            
            for row in cursor.fetchall():
                writer.writerow([
                    row['timestamp'],
                    row['device_name'],
                    row['vendor_id'] or '',
                    row['product_id'] or '',
                    row['transfer_type'],
                    row['operation_type'] or '',
                    row['file_path'] or '',
                    f"0x{row['endpoint_address']:02x}" if row['endpoint_address'] else '',
                    row['data_size'] or 0,
                    row['data_preview'] or ''
                ])
    
    def export_usb_transfers_to_json(self, output_path: str) -> None:
        """
        Export USB data transfers to JSON file.
        
        Args:
            output_path: Path to output JSON file
        """
        import json
        
        cursor = self._get_cursor()
        cursor.execute('''
            SELECT 
                udt.ts as timestamp,
                d.name as device_name,
                d.vendor_id,
                d.product_id,
                udt.transfer_type,
                udt.operation_type,
                udt.file_path,
                udt.endpoint_address,
                udt.data_size,
                udt.data_preview
            FROM usb_data_transfers udt
            JOIN devices d ON udt.device_id = d.id
            ORDER BY udt.ts
        ''')
        
        transfers = []
        for row in cursor.fetchall():
            transfers.append({
                'timestamp': row['timestamp'],
                'device': {
                    'name': row['device_name'],
                    'vendor_id': row['vendor_id'],
                    'product_id': row['product_id']
                },
                'transfer_type': row['transfer_type'],
                'operation_type': row['operation_type'],
                'file_path': row['file_path'],
                'endpoint': f"0x{row['endpoint_address']:02x}" if row['endpoint_address'] else None,
                'data_size': row['data_size'] or 0,
                'data_preview': row['data_preview']
            })
        
        with open(output_path, 'w', encoding='utf-8') as jsonfile:
            json.dump(transfers, jsonfile, indent=2)

    # New methods for malware scanning and security features
    
    def add_scan_result(self, device_id: int, path: str, sha256: str, size_bytes: int,
                       engine: str, verdict: str, rule_name: Optional[str] = None,
                       quarantine_path: Optional[str] = None, notes: Optional[Dict] = None) -> int:
        """
        Add a malware scan result to the database.
        
        Args:
            device_id: USB device ID
            path: File path
            sha256: SHA-256 hash of the file
            size_bytes: File size in bytes
            engine: Scanning engine used
            verdict: Scan verdict (clean, suspicious, infected, error)
            rule_name: Rule name (for YARA rules)
            quarantine_path: Path to quarantined file
            notes: Additional notes as JSON
            
        Returns:
            Scan result ID
        """
        import json
        
        cursor = self._get_cursor()
        cursor.execute('''
            INSERT INTO usb_scan_results (device_id, ts, path, sha256, size_bytes, engine, 
                                        verdict, rule_name, quarantine_path, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (device_id, datetime.now().isoformat(), path, sha256, size_bytes, engine,
              verdict, rule_name, quarantine_path, json.dumps(notes) if notes else None))
        
        scan_id = cursor.lastrowid
        self.conn.commit()
        return scan_id if scan_id is not None else 0
    
    def get_scan_results(self, device_id: Optional[int] = None, verdict: Optional[str] = None,
                        q: Optional[str] = None, from_ts: Optional[str] = None,
                        to_ts: Optional[str] = None, page: int = 1, limit: int = 50) -> List[Dict]:
        """
        Get malware scan results with filtering and pagination.
        
        Args:
            device_id: Filter by device ID
            verdict: Filter by verdict
            q: Search query for path/hash
            from_ts: Filter from timestamp
            to_ts: Filter to timestamp
            page: Page number (1-based)
            limit: Number of records per page
            
        Returns:
            List of scan result dictionaries
        """
        cursor = self._get_cursor()
        
        # Build query
        query = '''
            SELECT sr.*, d.name as device_name, d.vendor_id, d.product_id
            FROM usb_scan_results sr
            JOIN usb_devices d ON sr.device_id = d.id
        '''
        
        conditions = []
        params = []
        
        if device_id:
            conditions.append('sr.device_id = ?')
            params.append(device_id)
        
        if verdict:
            conditions.append('sr.verdict = ?')
            params.append(verdict)
        
        if q:
            conditions.append('(sr.path LIKE ? OR sr.sha256 LIKE ?)')
            params.extend([f'%{q}%', f'%{q}%'])
        
        if from_ts:
            conditions.append('sr.ts >= ?')
            params.append(from_ts)
        
        if to_ts:
            conditions.append('sr.ts <= ?')
            params.append(to_ts)
        
        if conditions:
            query += ' WHERE ' + ' AND '.join(conditions)
        
        query += ' ORDER BY sr.ts DESC LIMIT ? OFFSET ?'
        params.extend([limit, (page - 1) * limit])
        
        cursor.execute(query, params)
        
        results = []
        for row in cursor.fetchall():
            result = dict(row)
            if result.get('notes'):
                import json as json_module
                try:
                    result['notes'] = json_module.loads(result['notes'])
                except json_module.JSONDecodeError:
                    pass
            results.append(result)
        
        return results
    
    def get_scan_results_count(self, device_id: Optional[int] = None, verdict: Optional[str] = None,
                              q: Optional[str] = None, from_ts: Optional[str] = None,
                              to_ts: Optional[str] = None) -> int:
        """
        Get count of malware scan results with filtering.
        
        Args:
            device_id: Filter by device ID
            verdict: Filter by verdict
            q: Search query for path/hash
            from_ts: Filter from timestamp
            to_ts: Filter to timestamp
            
        Returns:
            Count of scan results
        """
        cursor = self._get_cursor()
        
        query = 'SELECT COUNT(*) FROM usb_scan_results sr'
        conditions = []
        params = []
        
        if device_id:
            conditions.append('sr.device_id = ?')
            params.append(device_id)
        
        if verdict:
            conditions.append('sr.verdict = ?')
            params.append(verdict)
        
        if q:
            conditions.append('(sr.path LIKE ? OR sr.sha256 LIKE ?)')
            params.extend([f'%{q}%', f'%{q}%'])
        
        if from_ts:
            conditions.append('sr.ts >= ?')
            params.append(from_ts)
        
        if to_ts:
            conditions.append('sr.ts <= ?')
            params.append(to_ts)
        
        if conditions:
            query += ' WHERE ' + ' AND '.join(conditions)
        
        cursor.execute(query, params)
        return cursor.fetchone()[0]
    
    def add_security_event(self, event_type: str, device_id: int, details: Optional[Dict] = None) -> int:
        """
        Add a security event to the database.
        
        Args:
            event_type: Type of security event (hid_alert, auto_block, scan_error)
            device_id: USB device ID
            details: Event details as JSON
            
        Returns:
            Security event ID
        """
        import json
        
        cursor = self._get_cursor()
        cursor.execute('''
            INSERT INTO security_events (ts, type, device_id, details)
            VALUES (?, ?, ?, ?)
        ''', (datetime.now().isoformat(), event_type, device_id, 
              json.dumps(details) if details else None))
        
        event_id = cursor.lastrowid
        self.conn.commit()
        return event_id if event_id is not None else 0
    
    def get_security_events(self, event_type: Optional[str] = None, device_id: Optional[int] = None,
                           from_ts: Optional[str] = None, to_ts: Optional[str] = None,
                           limit: int = 100) -> List[Dict]:
        """
        Get security events with filtering.
        
        Args:
            event_type: Filter by event type
            device_id: Filter by device ID
            from_ts: Filter from timestamp
            to_ts: Filter to timestamp
            limit: Maximum number of records
            
        Returns:
            List of security event dictionaries
        """
        cursor = self._get_cursor()
        
        # Build query
        query = '''
            SELECT se.*, d.name as device_name, d.vendor_id, d.product_id
            FROM security_events se
            JOIN usb_devices d ON se.device_id = d.id
        '''
        
        conditions = []
        params = []
        
        if event_type:
            conditions.append('se.type = ?')
            params.append(event_type)
        
        if device_id:
            conditions.append('se.device_id = ?')
            params.append(device_id)
        
        if from_ts:
            conditions.append('se.ts >= ?')
            params.append(from_ts)
        
        if to_ts:
            conditions.append('se.ts <= ?')
            params.append(to_ts)
        
        if conditions:
            query += ' WHERE ' + ' AND '.join(conditions)
        
        query += ' ORDER BY se.ts DESC LIMIT ?'
        params.append(limit)
        
        cursor.execute(query, params)
        
        events = []
        for row in cursor.fetchall():
            event = dict(row)
            if event.get('details'):
                import json as json_module
                try:
                    event['details'] = json_module.loads(event['details'])
                except json_module.JSONDecodeError:
                    pass
            events.append(event)
        
        return events
    
    def get_scan_summary(self, device_id: Optional[int] = None) -> Dict:
        """
        Get summary statistics for malware scans.
        
        Args:
            device_id: Filter by device ID (optional)
            
        Returns:
            Dictionary with scan summary statistics
        """
        cursor = self._get_cursor()
        
        # Build query
        query = '''
            SELECT 
                COUNT(*) as total_scanned,
                SUM(CASE WHEN verdict = 'clean' THEN 1 ELSE 0 END) as clean,
                SUM(CASE WHEN verdict = 'suspicious' THEN 1 ELSE 0 END) as suspicious,
                SUM(CASE WHEN verdict = 'infected' THEN 1 ELSE 0 END) as infected,
                SUM(CASE WHEN verdict = 'error' THEN 1 ELSE 0 END) as errors,
                COUNT(DISTINCT quarantine_path) as quarantined
            FROM usb_scan_results
        '''
        
        params = []
        if device_id:
            query += ' WHERE device_id = ?'
            params.append(device_id)
        
        cursor.execute(query, params)
        return dict(cursor.fetchone())
    
    def export_scan_results(self, device_id: Optional[int] = None, from_ts: Optional[str] = None,
                           to_ts: Optional[str] = None, verdict: Optional[str] = None, 
                           format_type: str = 'csv') -> str:
        """
        Export scan results to CSV or JSON.
        
        Args:
            device_id: Filter by device ID
            from_ts: Filter from timestamp
            to_ts: Filter to timestamp
            verdict: Filter by verdict
            format_type: Export format ('csv' or 'json')
            
        Returns:
            Exported data as string
        """
        cursor = self._get_cursor()
        
        # Build query
        query = '''
            SELECT sr.ts, d.name as device_name, d.vendor_id, d.product_id, 
                   sr.path, sr.sha256, sr.size_bytes, sr.engine, sr.verdict, 
                   sr.rule_name, sr.quarantine_path
            FROM usb_scan_results sr
            JOIN usb_devices d ON sr.device_id = d.id
        '''
        
        conditions = []
        params = []
        
        if device_id:
            conditions.append('sr.device_id = ?')
            params.append(device_id)
        
        if verdict:
            conditions.append('sr.verdict = ?')
            params.append(verdict)
        
        if from_ts:
            conditions.append('sr.ts >= ?')
            params.append(from_ts)
        
        if to_ts:
            conditions.append('sr.ts <= ?')
            params.append(to_ts)
        
        if conditions:
            query += ' WHERE ' + ' AND '.join(conditions)
        
        query += ' ORDER BY sr.ts ASC'
        
        cursor.execute(query, params)
        
        if format_type == 'csv':
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(['Timestamp', 'Device', 'Vendor ID', 'Product ID', 'Path', 
                           'SHA-256', 'Size (bytes)', 'Engine', 'Verdict', 'Rule', 'Quarantine Path'])
            
            for row in cursor.fetchall():
                writer.writerow(row)
            
            return output.getvalue()
        else:  # JSON
            import json
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    'timestamp': row[0],
                    'device': {
                        'name': row[1],
                        'vendor_id': row[2],
                        'product_id': row[3]
                    },
                    'path': row[4],
                    'sha256': row[5],
                    'size_bytes': row[6],
                    'engine': row[7],
                    'verdict': row[8],
                    'rule': row[9],
                    'quarantine_path': row[10]
                })
            
            return json.dumps(results, indent=2)
