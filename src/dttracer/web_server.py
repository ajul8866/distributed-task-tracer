import json
import asyncio
from typing import Dict, Any, Callable, Optional
from datetime import datetime

import websockets
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.websockets import WebSocketState

from .settings import get_settings

settings = get_settings()

app = FastAPI()

class ConnectionManager:
    def __init__(self):
        # Store active connections by client ID (e.g., 'ui', 'tui')
        self.active_connections: Dict[str, WebSocket] = {}
        self.handlers: Dict[str, Callable[[Dict[str, Any]], None]] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        if client_id in self.active_connections:
            # If a client with the same ID connects, close the old one.
            old_ws = self.active_connections.pop(client_id)
            if old_ws.client_state != WebSocketState.DISCONNECTED:
                await old_ws.close(code=1008, reason="New client connected with the same ID.")
        self.active_connections[client_id] = websocket

    def disconnect(self, client_id: str):
        self.active_connections.pop(client_id, None)

    async def send_personal_message(self, message: str, client_id: str):
        if client_id in self.active_connections:
            websocket = self.active_connections[client_id]
            if websocket.client_state == WebSocketState.CONNECTED:
                await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in list(self.active_connections.values()):
            if connection.client_state == WebSocketState.CONNECTED:
                try:
                    await connection.send_text(message)
                except Exception as e:
                    print(f"Error sending to websocket: {e}")

manager = ConnectionManager()

def register_websocket_handler(handler_name: str, handler: Callable[[Dict[str, Any]], None]):
    """Registers a handler for incoming websocket messages."""
    manager.handlers[handler_name] = handler
    print(f"Registered handler for '{handler_name}'")

async def notify_frontend(payload: Dict[str, Any]):
    """Sends a payload to the connected frontend (if any)."""
    message = json.dumps(payload)
    # Typically, we broadcast to the 'web' client.
    await manager.send_personal_message(message, "web")

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await manager.connect(websocket, client_id)
    try:
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                print(f"Received message from {client_id}: {message}")

                # Use a 'type' field in the message to dispatch
                handler_type = message.get("type")
                if handler_type and handler_type in manager.handlers:
                    manager.handlers[handler_type](message)
                else:
                    print(f"No handler for message type '{handler_type}'")

            except json.JSONDecodeError:
                print(f"Received invalid JSON from {client_id}")
            except Exception as e:
                print(f"Error handling message from {client_id}: {e}")
                # Could send an error message back if needed
                # await websocket.send_text(json.dumps({"error": str(e)}))

    except WebSocketDisconnect:
        manager.disconnect(client_id)
        print(f"Client {client_id} disconnected.")
    except Exception as e:
        print(f"WebSocket error for client {client_id}: {e}")
        manager.disconnect(client_id)
