"""Transports span data from tracer to collector."""

import abc
import json
import socket
import threading
import time
from typing import Any, Dict, List, Optional

from dttracer.logger import logger
from dttracer.settings import SETTINGS
from dttracer.span import Span


class TransportException(Exception):
    """Exception raised for errors in the Transport layer."""


class TransportBase(abc.ABC):
    """Abstract base class for transport mechanisms."""

    @abc.abstractmethod
    def send(self, span: Span) -> None:
        """Send a single span."""
        pass

    @abc.abstractmethod
    def send_batch(self, spans: List[Span]) -> None:
        """Send a batch of spans."""
        pass

    @abc.abstractmethod
    def flush(self, timeout: Optional[float] = None) -> None:
        """Flush any pending spans."""
        pass

    @abc.abstractmethod
    def close(self) -> None:
        """Close the transport and release resources."""
        pass


class UdpTransport(TransportBase):
    """Sends span data over UDP."""

    def __init__(self, host: str = "localhost", port: int = SETTINGS.collector_port):
        self.host = host
        self.port = port
        self._socket = None
        self._lock = threading.Lock()
        self._connect()

    def _connect(self) -> None:
        """Create a UDP socket."""
        try:
            self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        except OSError as e:
            logger.error(f"Failed to create UDP socket: {e}")
            raise TransportException("UDP socket creation failed") from e

    def send(self, span: Span) -> None:
        """Send a single span."""
        self.send_batch([span])

    def send_batch(self, spans: List[Span]) -> None:
        """Send a batch of spans."""
        if not self._socket:
            raise TransportException("UDP socket is not connected.")

        data_to_send = []
        for span in spans:
            try:
                data_to_send.append(span.to_dict())
            except Exception as e:
                logger.warning(f"Could not serialize span {span.trace_id}:{span.id}: {e}")

        if not data_to_send:
            return

        message = json.dumps(data_to_send).encode("utf-8")

        with self._lock:
            try:
                self._socket.sendto(message, (self.host, self.port))
            except OSError as e:
                logger.error(f"Failed to send data to collector at {self.host}:{self.port}: {e}")
                # Consider implementing a retry or fallback mechanism here
                raise TransportException("UDP send failed") from e

    def flush(self, timeout: Optional[float] = None) -> None:
        """UDP is connectionless, so flushing is a no-op."""
        logger.debug("UDP transport flush called (no-op).")

    def close(self) -> None:
        """Close the UDP socket."""
        with self._lock:
            if self._socket:
                try:
                    self._socket.close()
                    logger.debug("UDP transport closed.")
                except OSError as e:
                    logger.error(f"Error closing UDP socket: {e}")
                finally:
                    self._socket = None


class HttpTransport(TransportBase):
    """Sends span data over HTTP."""

    def __init__(self, endpoint: str = f"http://localhost:{SETTINGS.web_server_port}/api/spans"):
        self.endpoint = endpoint
        try:
            import requests
        except ImportError:
            logger.critical("'requests' library is not installed. HttpTransport cannot be used.")
            raise TransportException("HTTP client library 'requests' not found.")
        self._session = requests.Session()
        # TODO: Add retry logic, timeouts, and authentication
        self._session.headers.update({"Content-Type": "application/json"})
        logger.info(f"HttpTransport initialized for endpoint: {self.endpoint}")

    def send(self, span: Span) -> None:
        """Send a single span."""
        self.send_batch([span])

    def send_batch(self, spans: List[Span]) -> None:
        """Send a batch of spans via HTTP POST."""
        if not self._session:
            raise TransportException("HTTP session is not initialized.")

        data_to_send = []
        for span in spans:
            try:
                data_to_send.append(span.to_dict())
            except Exception as e:
                logger.warning(f"Could not serialize span {span.trace_id}:{span.id}: {e}")

        if not data_to_send:
            return

        try:
            response = self._session.post(self.endpoint, json=data_to_send, timeout=5)
            response.raise_for_status()  # Raise an exception for bad status codes (4xx or 5xx)
        except Exception as e:
            logger.error(f"Failed to send data to HTTP endpoint {self.endpoint}: {e}")
            # Consider implementing a retry or fallback mechanism here
            raise TransportException("HTTP request failed") from e

    def flush(self, timeout: Optional[float] = None) -> None:
        """HTTP requests are synchronous, so flushing is a no-op."""
        logger.debug("HTTP transport flush called (no-op).")

    def close(self) -> None:
        """Close the HTTP session."""
        if self._session:
            self._session.close()
            logger.debug("HTTP transport closed.")
            self._session = None


class NoOpTransport(TransportBase):
    """A transport that does nothing. Used for testing or when tracing is disabled."""

    def send(self, span: Span) -> None:
        pass

    def send_batch(self, spans: List[Span]) -> None:
        pass

    def flush(self, timeout: Optional[float] = None) -> None:
        pass

    def close(self) -> None:
        pass