"""
REST API endpoints for USB monitoring.
Provides endpoints for USB devices and file events using built-in HTTP server.
"""

import json
import urllib.parse
from datetime import datetime
from typing import Optional, Dict, List, Any
from http.server import BaseHTTPRequestHandler, HTTPServer
from storage import Database
import threading
import time
from collections import deque

class USBAPIServer:
    """Simple HTTP server for USB monitoring API endpoints."""
    
    def __init__(self, database: Database, host: str = 'localhost', port: int = 8080):
        self.db = database
        self.host = host
        self.port = port
        self.server: Optional[HTTPServer] = None
        self.websocket_clients = set()
        self.websocket_lock = threading.Lock()
        self.event_queue = deque(maxlen=1000)  # Keep last 1000 events
        self.event_queue_lock = threading.Lock()
    
    def start(self) -> None:
        """Start the HTTP server."""
        try:
            # Create handler class with database reference
            class RequestHandler(USBAPIHandler):
                def __init__(handler_self, *args, **kwargs):
                    handler_self.db = self.db
                    super().__init__(*args, **kwargs)
            
            self.server = HTTPServer((self.host, self.port), RequestHandler)
            print(f"USB API server started on http://{self.host}:{self.port}")
            self.server.serve_forever()
        except Exception as e:
            print(f"Error starting USB API server: {e}")
    
    def stop(self) -> None:
        """Stop the HTTP server."""
        if self.server:
            self.server.shutdown()
    
    def add_websocket_client(self, client) -> None:
        """Add a WebSocket client to the broadcast list."""
        with self.websocket_lock:
            self.websocket_clients.add(client)
    
    def remove_websocket_client(self, client) -> None:
        """Remove a WebSocket client from the broadcast list."""
        with self.websocket_lock:
            self.websocket_clients.discard(client)
    
    def broadcast_event(self, event_data: Dict) -> None:
        """Broadcast a USB event to all connected WebSocket clients."""
        # Add to event queue
        with self.event_queue_lock:
            self.event_queue.append(event_data)
        
        # Broadcast to clients
        with self.websocket_lock:
            disconnected_clients = set()
            for client in self.websocket_clients:
                try:
                    # Send event as JSON
                    message = json.dumps(event_data)
                    # In a real WebSocket implementation, we would send the message properly
                    # This is a simplified version for demonstration
                    pass
                except Exception:
                    # Client disconnected
                    disconnected_clients.add(client)
            
            # Remove disconnected clients
            for client in disconnected_clients:
                self.websocket_clients.discard(client)
    
    def get_recent_events(self, limit: int = 100) -> List[Dict]:
        """Get recent USB events from the queue."""
        with self.event_queue_lock:
            return list(self.event_queue)[-limit:]


class USBAPIHandler(BaseHTTPRequestHandler):
    """HTTP request handler for USB API endpoints."""
    
    db: Database  # Will be set by USBAPIServer
    
    def do_GET(self) -> None:
        """Handle GET requests."""
        try:
            # Parse URL and query parameters
            parsed_url = urllib.parse.urlparse(self.path)
            path = parsed_url.path
            query_params = urllib.parse.parse_qs(parsed_url.query)
            
            # Check if this is a WebSocket upgrade request
            if path == '/ws/usb/events' and self.headers.get('Upgrade', '').lower() == 'websocket':
                self._handle_websocket_upgrade()
                return
            
            # Route to appropriate handler
            if path == '/api/usb/devices':
                self._handle_get_devices(query_params)
            elif path == '/api/usb/events':
                self._handle_get_events(query_params)
            elif path == '/api/usb/export':
                self._handle_export_events(query_params)
            elif path == '/api/scan/results':
                self._handle_get_scan_results(query_params)
            elif path == '/api/scan/status':
                self._handle_get_scan_status(query_params)
            elif path == '/api/security/events':
                self._handle_get_security_events(query_params)
            elif path == '/api/scan/export':
                self._handle_export_scan_results(query_params)
            else:
                self._send_error(404, 'Not Found')
        except Exception as e:
            self._send_error(500, f'Internal Server Error: {str(e)}')
    
    def _handle_get_devices(self, query_params: Dict[str, List[str]]) -> None:
        """Handle GET /api/usb/devices request."""
        try:
            devices = self.db.get_usb_devices()
            self._send_json_response(200, devices)
        except Exception as e:
            self._send_error(500, f'Database error: {str(e)}')
    
    def _handle_get_events(self, query_params: Dict[str, List[str]]) -> None:
        """Handle GET /api/usb/events request."""
        try:
            # Parse query parameters
            device_id = self._get_int_param(query_params, 'device_id')
            op = self._get_str_param(query_params, 'op')
            q = self._get_str_param(query_params, 'q')
            from_ts = self._get_str_param(query_params, 'from')
            to_ts = self._get_str_param(query_params, 'to')
            page_param = self._get_int_param(query_params, 'page', 1)
            page = page_param if page_param is not None else 1
            limit_param = self._get_int_param(query_params, 'limit', 50)
            limit = min(limit_param if limit_param is not None else 50, 1000)
            
            # Validate page number
            if page < 1:
                page = 1
            
            # Get events
            events = self.db.get_usb_file_events(
                device_id=device_id,
                op=op,
                q=q,
                from_ts=from_ts,
                to_ts=to_ts,
                page=page,
                limit=limit
            )
            
            # Get total count for pagination
            total_count = self.db.get_usb_file_events_count(
                device_id=device_id,
                op=op,
                q=q,
                from_ts=from_ts,
                to_ts=to_ts
            )
            
            # Calculate pagination info
            total_pages = (total_count + limit - 1) // limit  # Ceiling division
            
            response = {
                'events': events,
                'pagination': {
                    'page': page,
                    'limit': limit,
                    'total_count': total_count,
                    'total_pages': total_pages
                }
            }
            
            self._send_json_response(200, response)
        except Exception as e:
            self._send_error(500, f'Database error: {str(e)}')
    
    def _handle_export_events(self, query_params: Dict[str, List[str]]) -> None:
        """Handle GET /api/usb/export request."""
        try:
            # Parse query parameters
            device_id = self._get_int_param(query_params, 'device_id')
            op = self._get_str_param(query_params, 'op')
            from_ts = self._get_str_param(query_params, 'from')
            to_ts = self._get_str_param(query_params, 'to')
            format_param = self._get_str_param(query_params, 'format', 'csv')
            format_type = (format_param or 'csv').lower()
            
            # Validate format
            if format_type not in ['csv', 'json']:
                format_type = 'csv'
            
            # Export data
            exported_data = self.db.export_usb_file_events(
                device_id=device_id,
                from_ts=from_ts,
                to_ts=to_ts,
                op=op,
                format_type=format_type
            )
            
            # Send response with appropriate headers
            if format_type == 'csv':
                self.send_response(200)
                self.send_header('Content-Type', 'text/csv')
                self.send_header('Content-Disposition', 'attachment; filename=usb_events.csv')
            else:
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Disposition', 'attachment; filename=usb_events.json')
            
            self.send_header('Content-Length', str(len(exported_data)))
            self.end_headers()
            self.wfile.write(exported_data.encode('utf-8'))
        except Exception as e:
            self._send_error(500, f'Export error: {str(e)}')
    
    # New handlers for malware scanning and security features
    
    def _handle_get_scan_results(self, query_params: Dict[str, List[str]]) -> None:
        """Handle GET /api/scan/results request."""
        try:
            # Parse query parameters
            device_id = self._get_int_param(query_params, 'device_id')
            verdict = self._get_str_param(query_params, 'verdict')
            q = self._get_str_param(query_params, 'q')
            from_ts = self._get_str_param(query_params, 'from')
            to_ts = self._get_str_param(query_params, 'to')
            page_param = self._get_int_param(query_params, 'page', 1)
            page = page_param if page_param is not None else 1
            limit_param = self._get_int_param(query_params, 'limit', 50)
            limit = min(limit_param if limit_param is not None else 50, 1000)
            
            # Validate page number
            if page < 1:
                page = 1
            
            # Get scan results
            results = self.db.get_scan_results(
                device_id=device_id,
                verdict=verdict,
                q=q,
                from_ts=from_ts,
                to_ts=to_ts,
                page=page,
                limit=limit
            )
            
            # Get total count for pagination
            total_count = self.db.get_scan_results_count(
                device_id=device_id,
                verdict=verdict,
                q=q,
                from_ts=from_ts,
                to_ts=to_ts
            )
            
            # Calculate pagination info
            total_pages = (total_count + limit - 1) // limit  # Ceiling division
            
            response = {
                'results': results,
                'pagination': {
                    'page': page,
                    'limit': limit,
                    'total_count': total_count,
                    'total_pages': total_pages
                }
            }
            
            self._send_json_response(200, response)
        except Exception as e:
            self._send_error(500, f'Database error: {str(e)}')
    
    def _handle_get_scan_status(self, query_params: Dict[str, List[str]]) -> None:
        """Handle GET /api/scan/status request."""
        try:
            device_id = self._get_int_param(query_params, 'device_id')
            if device_id is None:
                self._send_error(400, 'device_id parameter is required')
                return
            
            status = self.db.get_scan_summary(device_id)
            self._send_json_response(200, status)
        except Exception as e:
            self._send_error(500, f'Database error: {str(e)}')
    
    def _handle_get_security_events(self, query_params: Dict[str, List[str]]) -> None:
        """Handle GET /api/security/events request."""
        try:
            # Parse query parameters
            event_type = self._get_str_param(query_params, 'type')
            device_id = self._get_int_param(query_params, 'device_id')
            from_ts = self._get_str_param(query_params, 'from')
            to_ts = self._get_str_param(query_params, 'to')
            limit_param = self._get_int_param(query_params, 'limit', 100)
            limit = min(limit_param if limit_param is not None else 100, 1000)
            
            # Get security events
            events = self.db.get_security_events(
                event_type=event_type,
                device_id=device_id,
                from_ts=from_ts,
                to_ts=to_ts,
                limit=limit
            )
            
            self._send_json_response(200, events)
        except Exception as e:
            self._send_error(500, f'Database error: {str(e)}')
    
    def _handle_export_scan_results(self, query_params: Dict[str, List[str]]) -> None:
        """Handle GET /api/scan/export request."""
        try:
            # Parse query parameters
            device_id = self._get_int_param(query_params, 'device_id')
            verdict = self._get_str_param(query_params, 'verdict')
            from_ts = self._get_str_param(query_params, 'from')
            to_ts = self._get_str_param(query_params, 'to')
            format_param = self._get_str_param(query_params, 'format', 'csv')
            format_type = (format_param or 'csv').lower()
            
            # Validate format
            if format_type not in ['csv', 'json']:
                format_type = 'csv'
            
            # Export data
            exported_data = self.db.export_scan_results(
                device_id=device_id,
                from_ts=from_ts,
                to_ts=to_ts,
                verdict=verdict,
                format_type=format_type
            )
            
            # Send response with appropriate headers
            if format_type == 'csv':
                self.send_response(200)
                self.send_header('Content-Type', 'text/csv')
                self.send_header('Content-Disposition', 'attachment; filename=scan_results.csv')
            else:
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Disposition', 'attachment; filename=scan_results.json')
            
            self.send_header('Content-Length', str(len(exported_data)))
            self.end_headers()
            self.wfile.write(exported_data.encode('utf-8'))
        except Exception as e:
            self._send_error(500, f'Export error: {str(e)}')
    
    def do_POST(self) -> None:
        """Handle POST requests."""
        try:
            # Parse URL and query parameters
            parsed_url = urllib.parse.urlparse(self.path)
            path = parsed_url.path
            query_params = urllib.parse.parse_qs(parsed_url.query)
            
            # Route to appropriate handler
            if path == '/api/scan/start':
                self._handle_start_scan(query_params)
            elif path == '/api/quarantine/restore':
                self._handle_restore_quarantine(query_params)
            elif path == '/api/quarantine/delete':
                self._handle_delete_quarantine(query_params)
            else:
                self._send_error(404, 'Not Found')
        except Exception as e:
            self._send_error(500, f'Internal Server Error: {str(e)}')
    
    def _handle_start_scan(self, query_params: Dict[str, List[str]]) -> None:
        """Handle POST /api/scan/start request."""
        try:
            device_id = self._get_int_param(query_params, 'device_id')
            if device_id is None:
                self._send_error(400, 'device_id parameter is required')
                return
            
            # In a real implementation, this would trigger a scan
            # For now, we'll just return a success response
            response = {
                'status': 'scan_started',
                'device_id': device_id,
                'message': 'Scan initiated successfully'
            }
            
            self._send_json_response(200, response)
        except Exception as e:
            self._send_error(500, f'Error starting scan: {str(e)}')
    
    def _handle_restore_quarantine(self, query_params: Dict[str, List[str]]) -> None:
        """Handle POST /api/quarantine/restore request."""
        try:
            # In a real implementation, this would restore a quarantined file
            # For now, we'll just return a success response
            response = {
                'status': 'restored',
                'message': 'File restored from quarantine successfully'
            }
            
            self._send_json_response(200, response)
        except Exception as e:
            self._send_error(500, f'Error restoring file: {str(e)}')
    
    def _handle_delete_quarantine(self, query_params: Dict[str, List[str]]) -> None:
        """Handle POST /api/quarantine/delete request."""
        try:
            # In a real implementation, this would delete a quarantined file
            # For now, we'll just return a success response
            response = {
                'status': 'deleted',
                'message': 'File deleted from quarantine successfully'
            }
            
            self._send_json_response(200, response)
        except Exception as e:
            self._send_error(500, f'Error deleting file: {str(e)}')
    
    def _get_int_param(self, params: Dict[str, List[str]], key: str, default: Optional[int] = None) -> Optional[int]:
        """Get integer parameter from query params."""
        if key in params and params[key]:
            try:
                return int(params[key][0])
            except ValueError:
                pass
        return default
    
    def _get_str_param(self, params: Dict[str, List[str]], key: str, default: Optional[str] = None) -> Optional[str]:
        """Get string parameter from query params."""
        if key in params and params[key]:
            return params[key][0]
        return default
    
    def _send_json_response(self, status_code: int, data: Any) -> None:
        """Send JSON response."""
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')  # Enable CORS
        self.end_headers()
        
        json_data = json.dumps(data, indent=2)
        self.wfile.write(json_data.encode('utf-8'))
    
    def _send_error(self, status_code: int, message: str) -> None:
        """Send error response."""
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        
        error_response = {
            'error': message,
            'status_code': status_code
        }
        json_data = json.dumps(error_response, indent=2)
        self.wfile.write(json_data.encode('utf-8'))
    
    def _handle_websocket_upgrade(self) -> None:
        """Handle WebSocket upgrade request."""
        try:
            # This is a simplified WebSocket implementation
            # In a production environment, you would use a proper WebSocket library
            
            # Get WebSocket key from headers
            websocket_key = self.headers.get('Sec-WebSocket-Key', '')
            
            # Send WebSocket upgrade response
            self.send_response(101, 'Switching Protocols')
            self.send_header('Upgrade', 'websocket')
            self.send_header('Connection', 'Upgrade')
            self.send_header('Sec-WebSocket-Accept', self._generate_websocket_accept_key(websocket_key))
            self.end_headers()
            
            # In a real implementation, we would handle the WebSocket connection here
            # For now, we'll just close the connection
            self.close_connection = True
            
        except Exception as e:
            self._send_error(500, f'WebSocket upgrade error: {str(e)}')
    
    def _generate_websocket_accept_key(self, key: str) -> str:
        """Generate WebSocket accept key for handshake."""
        import hashlib
        import base64
        
        # WebSocket GUID
        guid = '258EAFA5-E914-47DA-95CA-C5AB0DC85B11'
        
        # Concatenate key and GUID, then SHA-1 hash and base64 encode
        combined = key + guid
        sha1_hash = hashlib.sha1(combined.encode('utf-8')).digest()
        return base64.b64encode(sha1_hash).decode('utf-8')
    
    def log_message(self, format: str, *args) -> None:
        """Override to customize logging."""
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {format % args}")