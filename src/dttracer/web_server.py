from .ui.web import ViewController
from .collector import get_collector
from .transport import listen_for_updates
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs


# --- Global State ---
# Simple in-memory store for trace data. In a real-world scenario,
# this would be replaced by a more robust storage like Redis or a database.
TRACES = {}


# --- Data Handling ---

# The view controller is now responsible for data logic.
# We initialize it once.
_collector = get_collector()
_view_controller = ViewController(_collector)

def update_traces(span_data):
    """Callback for the transport layer to update our global trace store."""
    global TRACES
    span_id = span_data.get('span_id')
    if span_id:
        TRACES[span_id] = span_data
    # Optional: clear old data periodically to prevent memory leaks

# --- HTTP Server ---
class TracerAPIHandler(BaseHTTPRequestHandler):
    def _set_cors_headers(self):
        """Sets headers for Cross-Origin Resource Sharing."""
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def do_OPTIONS(self):
        self.send_response(200)
        self._set_cors_headers()
        self.end_headers()

    def do_GET(self):
        """Handles GET requests to fetch trace data."""
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        # Delegate request handling to the ViewController
        data, headers = _view_controller.handle_request(path)

        if 'error' in data:
            self.send_error(404, "Endpoint not found")
            return
            
        self.send_response(200)
        self._set_cors_headers()
        for key, value in headers.items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode('utf-8'))

    def do_POST(self):
        """Handles POST requests to receive new span data."""
        if self.path != '/spans':
            self.send_error(404, "Endpoint not found")
            return

        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        try:
            span_data = json.loads(post_data.decode('utf-8'))
            update_traces(span_data)
            self.send_response(201)
            self.send_header('Content-type', 'application/json')
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(b'{"status": "ok"}')
        except (json.JSONDecodeError, TypeError):
            self.send_error(400, "Invalid JSON")


def run_server(port=8080):
    """Starts the HTTP server and the listener for background trace updates."""
    server_address = ('', port)
    httpd = HTTPServer(server_address, TracerAPIHandler)
    print(f"Starting web server on port {port}...")
    print("Access the UI at:")
    print(f"  - Web UI: http://localhost:{port}/") # We'll add a static file server later
    
    # Start the background listener to receive traces from other processes
    # This would typically run in a separate thread.
    # For simplicity, we'll mention it conceptually.
    print("Listening for trace updates...")
    # listen_for_updates(update_traces) # This is a placeholder for the real implementation

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
        httpd.server_close()
