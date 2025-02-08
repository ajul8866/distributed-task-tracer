import json
import logging
import socket
import threading
from typing import Callable, Dict, Any, Optional
from . import settings

logger = logging.getLogger(__name__)


class SpanSender:
    def __init__(self):
        self._sock: Optional[socket.socket] = None
        self._lock = threading.Lock()
        self._connect()

    def _connect(self):
        with self._lock:
            if self._sock:
                try:
                    self._sock.close()
                except OSError:
                    pass
            try:
                self._sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                self._sock.connect(settings.SOCKET_PATH)
                logger.info(f"Connected to collector at {settings.SOCKET_PATH}")
            except (FileNotFoundError, ConnectionRefusedError) as e:
                logger.error(f"Could not connect to collector at {settings.SOCKET_PATH}: {e}")
                self._sock = None

    def send_span(self, span_data: Dict[str, Any]):
        if not self._sock:
            logger.warning("Collector socket not connected. Re-attempting connection.")
            self._connect()
            if not self._sock:
                return

        try:
            message = json.dumps(span_data)
            with self._lock:
                self._sock.sendall(message.encode('utf-8'))
        except (ConnectionResetError, BrokenPipeError):
            logger.warning("Lost connection to collector. Attempting to reconnect.")
            self._connect()
        except OSError as e:
            logger.error(f"Error sending data to collector: {e}")
            # Invalidate the socket to force a reconnect on the next attempt
            with self._lock:
                if self._sock:
                    self._sock.close()
                    self._sock = None
        except (TypeError, json.JSONDecodeError) as e:
            logger.error(f"Invalid span data, could not encode/send: {e}")

    def close(self):
        with self._lock:
            if self._sock:
                try:
                    self._sock.close()
                except OSError:
                    pass
                self._sock = None


class SpanReceiver:
    def __init__(self, handler: Callable[[Dict[str, Any]], None]):
        self._handler = handler
        self._sock: Optional[socket.socket] = None
        self._running = False

    def start(self):
        self._sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._sock.bind(settings.SOCKET_PATH)
        self._sock.listen(1)
        self._running = True
        logger.info(f"Collector listening on {settings.SOCKET_PATH}")
        while self._running:
            try:
                conn, _ = self._sock.accept()
                threading.Thread(target=self._handle_connection, args=(conn,), daemon=True).start()
            except OSError:
                # This can happen when the socket is closed
                logger.info("Receiver socket closed.")
                break

    def _handle_connection(self, conn: socket.socket):
        with conn:
            while self._running:
                try:
                    data = conn.recv(4096)
                    if not data:
                        break
                    # We assume one span per message for simplicity,
                    # but could handle larger frames or delimiters if needed.
                    try:
                        span_data = json.loads(data.decode('utf-8'))
                        if not isinstance(span_data, dict):
                            raise TypeError("Span data must be a JSON object.")
                        self._handler(span_data)
                    except json.JSONDecodeError as e:
                        logger.error(f"Failed to decode JSON from client: {e}")
                    except TypeError as e:
                        logger.error(f"Received malformed data from client: {e}")
                except ConnectionResetError:
                    logger.warning("Client disconnected prematurely.")
                    break
                except OSError as e:
                    logger.error(f"Error receiving data: {e}")
                    break

    def stop(self):
        self._running = False
        if self._sock:
            self._sock.close()
        # Clean up the socket file
        import os
        try:
            os.unlink(settings.SOCKET_PATH)
        except OSError:
            pass
