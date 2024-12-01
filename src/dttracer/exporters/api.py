import json
import logging
import requests

from .base import Exporter, Span

logger = logging.getLogger(__name__)


class APIExporter(Exporter):
    def __init__(self, endpoint_url: str, api_key: str | None = None):
        self.endpoint_url = endpoint_url
        self.api_key = api_key
        self.session = requests.Session()
        if api_key:
            self.session.headers.update({'Authorization': f'Bearer {api_key}'})

    def export(self, span: Span):
        """Sends a span to the configured API endpoint."""
        payload = span.to_dict()
        try:
            response = self.session.post(
                self.endpoint_url,
                json=payload,
                timeout=5,
            )
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            logger.error("Failed to send span to %s: %s", self.endpoint_url, e)