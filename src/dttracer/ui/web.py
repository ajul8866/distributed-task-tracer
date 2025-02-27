"""Web-based user interface for the tracer."""

import json
import asyncio
from typing import Any, Dict, List
from datetime import datetime

from ..settings import get_settings
from .. import web_server
from ..collector import get_collector, Span

settings = get_settings()
collector = get_collector()

# This function will be called when the web_server.py is imported.
# It registers this module's `handle_message` function to process incoming
# messages from the WebSocket client.

def initialize():
    """Initializes the web UI by registering its message handler."""
    web_server.register_websocket_handler("ui_request", handle_message)
    print("Web UI initialized and handler registered.")


def handle_message(message: Dict[str, Any]):
    """Processes incoming messages from the frontend."""
    action = message.get("action")
    request_id = message.get("request_id")

    if action == "get_spans":
        spans = collector.get_all_spans()
        # Convert spans to a serializable format
        spans_data = [span.to_dict() for span in spans]
        response = {
            "type": "ui_response",
            "action": action,
            "request_id": request_id,
            "data": spans_data
        }
        # Use asyncio to run the async notification function
        asyncio.create_task(web_server.notify_frontend(response))
    else:
        print(f"Unknown action '{action}' in UI request")


def send_span_update(span: Span):
    """Sends a new or updated span to the frontend."""
    payload = {
        "type": "span_update",
        "data": span.to_dict()
    }
    asyncio.create_task(web_server.notify_frontend(payload))

# Call initialize when the module is imported to set up the connection.
initialize()
