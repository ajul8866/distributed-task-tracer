import json
import logging
from typing import Any, Dict

import requests

from dttracer.exporters.base import ExporterBase
from dttracer.settings import CollectorSettings

logger = logging.getLogger(__name__)


class APIExporter(ExporterBase):
    def __init__(self, settings: CollectorSettings):
        super().__init__(settings)
        self.endpoint = settings.collector_api_endpoint
        self.api_key = settings.collector_api_key
        self.session = requests.Session()

    def export(self, data: Dict[str, Any]):
        if not self.endpoint:
            logger.warning(
                "API exporter endpoint not configured. Skipping export."
            )
            return

        headers = {
            "Content-Type": "application/json",
            "X-API-KEY": self.api_key,
        }
        try:
            response = self.session.post(
                self.endpoint,
                data=json.dumps(data),
                headers=headers,
                timeout=self.settings.http_timeout,
            )
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            logger.error(
                "Failed to export data to API at %s: %s",
                self.endpoint,
                e,
            )
        except json.JSONEncodeError as e:
            logger.error(
                "Failed to encode data to JSON for API export: %s", e
            )
        except Exception as e:
            # Catch any other unexpected exceptions during export
            logger.error(
                "An unexpected error occurred during API export: %s", e
            )
