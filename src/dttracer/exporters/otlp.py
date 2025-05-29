"""OTLP Trace Exporter.

Sends trace data to an OTLP-compatible backend, such as Jaeger or Zipkin,
using gRPC or HTTP.

This module uses a native implementation based on gRPC and Protobuf to avoid
a heavy dependency on the full `opentelemetry-exporter-otlp-proto-grpc`
package.
"""
import json
from typing import Optional, Dict, Any

from ..span import Span
from ..settings import get_settings
from .base import Exporter

try:
    import requests
except ImportError:
    requests = None  # type: ignore


class OTLPExporter(Exporter):
    """An exporter that sends span data to an OTLP HTTP endpoint."""

    def __init__(
        self,
        endpoint: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None,
    ):
        """Initializes the OTLP exporter.

        Args:
            endpoint: The full URL of the OTLP endpoint's trace service.
                If not provided, it will be loaded from settings.
            headers: A dictionary of headers to include in the request.
                e.g., {'x-api-key': 'secret'}
            timeout: The timeout in seconds for the export request.
        """
        settings = get_settings()
        self.endpoint = endpoint or settings.otlp_endpoint
        self.headers = headers or {}
        self.timeout = timeout or 10

        if not self.endpoint:
            raise ValueError(
                "OTLP endpoint not configured. Set the DT_OTLP_ENDPOINT "
                "environment variable or pass 'endpoint' to the exporter."
            )
        if not requests:
            raise ImportError(
                "The 'requests' library is required for the OTLPExporter. "
                "Please install it with 'pip install requests'."
            )

    def _span_to_otlp_json(self, span: Span) -> Dict[str, Any]:
        """Converts a dttracer Span to an OTLP JSON resource/spans payload."""
        otlp_span = {
            "traceId": span.trace_id,
            "spanId": span.span_id,
            "parentSpanId": span.parent_span_id,
            "name": span.operation_name,
            "kind": "SPAN_KIND_INTERNAL", # dttracer spans are like internal operations
            "startTimeUnixNano": f"{int(span.start_time * 1e9)}",
            "endTimeUnixNano": f"{int(span.end_time * 1e9)}",
            "status": {
                "code": "STATUS_CODE_OK" if not span.error else "STATUS_CODE_ERROR",
                "message": span.status_message if span.error else "OK"
            },
            "attributes": {
                "service.name": span.service_name,
                "component": "dttracer",
                **span.tags
            },
            "events": [
                {
                    "name": log.get('level', 'log'),
                    "timeUnixNano": f"{int(log.get('timestamp', 0) * 1e9)}",
                    "attributes": { "message": log.get('message', ''), **log }
                } for log in span.logs
            ]
        }
        return otlp_span

    def export(self, spans: list[Span]) -> None:
        """Exports a list of spans to the configured OTLP endpoint.

        Args:
            spans: A list of finished dttracer Span objects.
        """
        if not spans:
            return

        resource_spans = {
            "resource": {
                "attributes": {
                    # A single resource attribute for the whole batch
                    "service.name": spans[0].service_name 
                }
            },
            "scopeSpans": {
                "scope": {
                    "name": "dttracer"
                },
                "spans": [self._span_to_otlp_json(span) for span in spans]
            },
            "schemaUrl": "https://opentelemetry.io/schemas/1.20.0"
        }

        payload = {
            "resourceSpans": [resource_spans]
        }

        headers = {
            "Content-Type": "application/json",
            **self.headers,
        }

        try:
            response = requests.post(
                self.endpoint,
                data=json.dumps(payload),
                headers=headers,
                timeout=self.timeout,
            )
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            # Log the error but don't crash the application
            # A real implementation would have a configurable logger
            print(f"OTLP Exporter failed to send spans: {e}")
