"""API exporter for sending trace data to external systems.

This module provides functionality to send trace data to an external
HTTP API endpoint, enabling integration with third-party monitoring
and observability platforms.
"""

import json
from typing import Any, Dict
import urllib.request
import urllib.error

from .base import BaseExporter


class APIExporter(BaseExporter):
    """Exports trace data to a configured API endpoint."""

    def __init__(self, api_url: str, headers: Dict[str, str] | None = None):
        """Initialize the exporter with an API endpoint and optional headers.

        Args:
            api_url: The full URL of the API endpoint to which data will be sent.
            headers: A dictionary of HTTP headers to include with the request.
        """
        super().__init__("api")
        self.api_url = api_url
        self.headers = headers or {}
        self._setup_default_headers()

    def _setup_default_headers(self):
        """Ensures the 'Content-Type' header is set to 'application/json'."""
        if "Content-Type" not in self.headers:
            self.headers["Content-Type"] = "application/json"

    def export(self, data: Dict[str, Any]):
        """Send trace data to the configured API endpoint.

        Serializes the provided dictionary to a JSON string and sends it
        as the body of a POST request.

        Args:
            data: A dictionary containing the trace data to be exported.

        Raises:
            urllib.error.URLError: If a network error occurs during the request.
        """
        json_data = json.dumps(data).encode("utf-8")

        req = urllib.request.Request(
            self.api_url,
            data=json_data,
            headers=self.headers,
            method="POST",
        )

        try:
            with urllib.request.urlopen(req) as response:
                if not (200 <= response.getcode() < 300):
                    response_body = response.read().decode("utf-8")
                    raise urllib.error.URLError(
                        f"API request failed with status {response.getcode()}: {response_body}"
                    )
        except urllib.error.URLError as e:
            # This exception could be logged or handled by the calling code.
            # For now, we re-raise it to make failures explicit.
            raise e

    def __repr__(self) -> str:
        """Return a string representation of the API exporter."""
        return f"APIExporter(api_url='{self.api_url}')"
