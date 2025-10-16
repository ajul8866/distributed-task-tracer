"""Transport layer for sending trace data."""

import abc
import json
from typing import Any, Dict, List, Optional

import httpx

from dttracer.settings import get_settings


class TransportError(Exception):
    """Exception raised when transport operations fail."""

    pass


class BaseTransport(abc.ABC):
    """Base class for trace data transport."""

    @abc.abstractmethod
    def send(self, data: List[Dict[str, Any]]) -> None:
        """Send trace data.

        Args:
            data: The trace data to send.

        Raises:
            TransportError: If sending fails.
        """
        pass


class HTTPTransport(BaseTransport):
    """HTTP transport for sending trace data to a collector."""

    def __init__(
        self,
        endpoint: Optional[str] = None,
        timeout: int = 10,
        headers: Optional[Dict[str, str]] = None,
    ):
        """Initialize HTTP transport.

        Args:
            endpoint: The collector endpoint URL. If None, uses settings.
            timeout: Request timeout in seconds.
            headers: Additional headers to include in requests.
        """
        settings = get_settings()
        self.endpoint = endpoint or settings.collector_endpoint
        self.timeout = timeout
        self.headers = headers or {"Content-Type": "application/json"}
        self.client = httpx.Client(timeout=timeout, headers=self.headers)

    def send(self, data: List[Dict[str, Any]]) -> None:
        """Send trace data via HTTP.

        Args:
            data: The trace data to send.

        Raises:
            TransportError: If sending fails.
        """
        try:
            response = self.client.post(
                f"{self.endpoint}/api/v1/spans",
                content=json.dumps(data),
            )
            response.raise_for_status()
        except httpx.HTTPError as e:
            raise TransportError(f"HTTP transport error: {e}") from e
        except Exception as e:
            raise TransportError(f"Unexpected error during transport: {e}") from e

    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()

    @property
    def name(self) -> str:
        """Get the name of the transport."""
        return "http"


class NoopTransport(BaseTransport):
    """No-op transport that doesn't send data anywhere."""

    def send(self, data: List[Dict[str, Any]]) -> None:
        """Pretend to send trace data.

        Args:
            data: The trace data to "send".
        """
        # Do nothing
        pass

    @property
    def name(self) -> str:
        """Get the name of the transport."""
        return "noop"
