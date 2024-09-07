"""Transport layer for sending span data from instrumented processes."""

import abc
import json
import socket
import threading
from typing import Any, Dict, Optional

import requests

from .settings import get_settings
from .span import Span


class TransportError(Exception):
    """Custom exception for transport-related errors."""
    pass


class Transport(abc.ABC):
    """Abstract base class for transporting trace data."""

    @abc.abstractmethod
    def send(self, data: Dict[str, Any]) -> None:
        """Sends serialized trace data.

        Args:
            data: A dictionary representing a serialized span.
        """
        pass

    @abc.abstractmethod
    def close(self) -> None:
        """Closes the transport connection and cleans up resources."""
        pass


class HttpTransport(Transport):
    """Sends spans to a central collector via an HTTP POST request."""

    def __init__(self, endpoint_url: Optional[str] = None):
        """Initializes the HTTP transport.

        Args:
            endpoint_url: The URL of the collector's ingest endpoint.
                          If None, it's read from the settings.
        """
        settings = get_settings()
        self.endpoint_url = endpoint_url or settings.collector_endpoint
        if not self.endpoint_url:
            raise TransportError("Collector endpoint URL is not configured.")
        
        # Use a requests.Session for connection pooling and performance
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})

    def send(self, data: Dict[str, Any]) -> None:
        """Sends a single span dictionary to the collector.

        Args:
            data: The serialized span dictionary.
        """
        try:
            response = self.session.post(self.endpoint_url, data=json.dumps(data), timeout=5)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            # In a real-world scenario, this would be logged and potentially
            # queued for retry. For now, we raise an error.
            raise TransportError(f"Failed to send span: {e}")

    def close(self) -> None:
        """Closes the underlying requests.Session."""
        self.session.close()


class UdpTransport(Transport):
    """Sends spans to a collector over UDP for lightweight, non-blocking delivery."""

    def __init__(self, host: Optional[str] = None, port: Optional[int] = None):
        """Initializes the UDP transport.

        Args:
            host: The collector's hostname or IP address.
            port: The collector's UDP port.
        """
        settings = get_settings()
        self.host = host or settings.collector_host
        self.port = port or settings.collector_udp_port
        if not self.host or not self.port:
            raise TransportError("Collector host and UDP port are not configured.")

        # Using a socket in a separate thread to avoid blocking the main application.
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._thread.start()

    def _run(self) -> None:
        """The main loop for the UDP sending thread."""
        while not self._stop_event.is_set():
            # In a real implementation, this would involve a queue.
            # For simplicity, this example assumes `send` is called less frequently.
            self._stop_event.wait(0.1)
        self._socket.close()

    def send(self, data: Dict[str, Any]) -> None:
        """Sends a single span dictionary over UDP.

        Args:
            data: The serialized span dictionary.
        """
        try:
            message = json.dumps(data).encode('utf-8')
            self._socket.sendto(message, (self.host, self.port))
        except (socket.error, TypeError) as e:
            raise TransportError(f"Failed to send span via UDP: {e}")

    def close(self) -> None:
        """Signals the thread to stop and closes the socket."""
        self._stop_event.set()
        self._thread.join(timeout=2)
        # The socket is closed in the _run thread upon exiting the loop.
