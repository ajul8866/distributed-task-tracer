"""Exporter for sending trace data to a custom API endpoint."""
import json
import aiohttp
from .base import BaseExporter
from ..span import Span
from ..settings import SETTINGS


class APIExporter(BaseExporter):
    """Exports spans to a configured API endpoint."""

    def __init__(self, endpoint_url: str, api_key: str | None = None):
        """Initialize the exporter with an API endpoint."""
        self.endpoint_url = endpoint_url
        self.api_key = api_key
        self.session: aiohttp.ClientSession | None = None

    async def export(self, span: Span):
        """Export a single span."""
        if not self.session:
            self.session = aiohttp.ClientSession()
        headers = {'Content-Type': 'application/json'}
        if self.api_key:
            headers['Authorization'] = f'Bearer {self.api_key}'
        payload = {
            'trace_id': span.trace_id,
            'span_id': span.span_id,
            'parent_span_id': span.parent_span_id,
            'operation_name': span.operation_name,
            'start_time': span.start_time.isoformat(),
            'end_time': span.end_time.isoformat(),
            'tags': span.tags,
            'logs': span.logs,
        }
        async with self.session.post(
            self.endpoint_url, headers=headers, data=json.dumps(payload)
        ) as response:
            if response.status >= 400:
                # TODO: Implement proper error handling/retry logic
                print(f"Failed to export span: {response.status}")

    async def close(self):
        """Close the aiohttp session."""
        if self.session:
            await self.session.close()
            self.session = None
