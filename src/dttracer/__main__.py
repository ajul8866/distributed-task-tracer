import asyncio
import argparse
import logging
import sys
import webbrowser
from pathlib import Path

from .settings import get_settings
from . import web_server
from .collector import get_collector, SpanEvent

# The TUI and Web UIs register themselves upon import
# by calling register_websocket_handler in web_server.py
from .ui.tui import run as run_tui
from .ui import web # Import to run its initialization logic

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

settings = get_settings()

def new_span_event(event: SpanEvent):
    """Callback for new span events, used to notify UIs."""
    if event.new_span:
        # Send the new span to the web UI if it's available
        web.send_span_update(event.new_span)

async def run_server(host: str, port: int, open_browser: bool):
    """Starts the server and opens the browser if requested."""
    # Get the correct path to the static files (assuming 'src/dttracer/ui/static')
    # Adjust if you have a different structure.
    # For example, if you have a 'static' dir at the project root.
    static_dir = Path(__file__).parent / "ui" / "static"
    if not static_dir.is_dir():
        # Create a dummy static directory and index.html if it doesn't exist
        static_dir.mkdir(parents=True, exist_ok=True)
        (static_dir / "index.html").write_text("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Distributed Task Tracer</title>
            <style>
                body { font-family: sans-serif; background-color: #f4f4f9; color: #333; }
                .container { max-width: 800px; margin: 2em auto; padding: 1em; border: 1px solid #ddd; border-radius: 5px; background-color: #fff; }
                h1 { color: #555; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Distributed Task Tracer</h1>
                <p>The server is running. A frontend client is required to view traces.</p>
            </div>
            <script>
                const clientId = 'web';
                const ws = new WebSocket(`ws://${window.location.host}/ws/${clientId}`);
                ws.onopen = () => {
                    console.log('WebSocket connection established.');
                    // Request initial data
                    ws.send(JSON.stringify({ type: 'ui_request', action: 'get_spans', request_id: 1 }));
                };
                ws.onmessage = (event) => {
                    console.log('Message from server:', event.data);
                };
                ws.onclose = () => {
                    console.log('WebSocket connection closed.');
                };
                ws.onerror = (error) => {
                    console.error('WebSocket error:', error);
                };
            </script>
        </body>
        </html>
        """)
        print(f"Created placeholder UI at {static_dir}")

    # Mount the static files directory to serve the frontend
    web_server.app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

    import uvicorn
    config = uvicorn.Config(web_server.app, host=host, port=port, log_level="info")
    server = uvicorn.Server(config)

    if open_browser:
        webbrowser.open(f"http://{host}:{port}")

    await server.serve()


def main():
    parser = argparse.ArgumentParser(description="Distributed Task Tracer: A toolkit for visualizing task pipelines.")
    parser.add_argument("--ui", choices=["web", "tui"], default="web", help="Choose the user interface.")
    parser.add_argument("--host", default=settings.WEB_HOST, help="Host for the web server.")
    parser.add_argument("--port", type=int, default=settings.WEB_PORT, help="Port for the web server.")
    parser.add_argument("--no-browser", action="store_true", help="Do not open the web browser automatically.")

    args = parser.parse_args()

    # Register the new span event callback
    collector = get_collector()
    collector.add_observer(new_span_event)

    if args.ui == "web":
        try:
            asyncio.run(run_server(args.host, args.port, not args.no_browser))
        except KeyboardInterrupt:
            print("\nShutting down server.")
            sys.exit(0)

    elif args.ui == "tui":
        run_tui()

if __name__ == "__main__":
    main()
