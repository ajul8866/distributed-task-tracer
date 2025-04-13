"""
OTLP Exporter

Distributed tracing exporter for OpenTelemetry Protocol (OTLP).
"""

import os
import logging
from typing import Dict, Any, Optional

# Import OTLP components with error handling for graceful degradation
try:
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.resources import SERVICE_NAME, SERVICE_VERSION, SERVICE_INSTANCE_ID

    OTLP_AVAILABLE = True
except ImportError:
    OTLP_AVAILABLE = False
    logging.warning(
        "OpenTelemetry components not found. OTLP export will be disabled. "
        "Install with: pip install opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp"
    )

from .base import BaseExporter


class OTLPExporter(BaseExporter):
    """Exports trace data to an OTLP-compatible backend."""

    def __init__(self,
                 endpoint: Optional[str] = None,
                 headers: Optional[Dict[str, str]] = None,
                 service_name: Optional[str] = None,
                 service_version: Optional[str] = None):
        """Initialize the OTLP exporter.

        Args:
            endpoint: The OTLP collector endpoint (e.g., 'http://localhost:4317').
                      Defaults to the OTEL_EXPORTER_OTLP_ENDPOINT environment variable.
            headers: A dictionary of headers to include in requests to the collector.
                     Defaults to the OTEL_EXPORTER_OTLP_HEADERS environment variable.
            service_name: The name of the service generating traces.
                          Defaults to the OTEL_SERVICE_NAME environment variable.
            service_version: The version of the service.
                            Defaults to the OTEL_SERVICE_VERSION environment variable.
        """
        self.logger = logging.getLogger(__name__)
        if not OTLP_AVAILABLE:
            self.logger.error("OpenTelemetry components are not installed. OTLPExporter is disabled.")
            self._tracer = None
            return

        self.endpoint = endpoint or os.getenv('OTEL_EXPORTER_OTLP_ENDPOINT')
        self.headers = headers or self._parse_headers_from_env()
        self.service_name = service_name or os.getenv('OTEL_SERVICE_NAME', 'dttracer')
        self.service_version = service_version or os.getenv('OTEL_SERVICE_VERSION', '1.0.0')

        self._setup_provider()

    def _parse_headers_from_env(self) -> Dict[str, str]:
        """Parses headers from the OTEL_EXPORTER_OTLP_HEADERS environment variable.
        The variable is expected to be a comma-separated list of key=value pairs.
        """
        headers_env = os.getenv('OTEL_EXPORTER_OTLP_HEADERS')
        if not headers_env:
            return {}

        headers = {}
        try:
            for pair in headers_env.split(','):
                key, value = pair.split('=', 1)
                headers[key.strip()] = value.strip()
        except ValueError:
            self.logger.warning(f"Could not parse OTEL_EXPORTER_OTLP_HEADERS: '{headers_env}'")
            return {}
        return headers

    def _setup_provider(self):
        """Configures the OpenTelemetry TracerProvider and exporter."""
        if not self.endpoint:
            self.logger.error("OTLP endpoint not configured. Set OTEL_EXPORTER_OTLP_ENDPOINT or pass 'endpoint' argument.")
            self._tracer = None
            return

        resource = Resource.create(
            attributes={
                SERVICE_NAME: self.service_name,
                SERVICE_VERSION: self.service_version,
                SERVICE_INSTANCE_ID: f"{self.service_name}-{os.getpid()}"
            }
        )

        trace.set_tracer_provider(TracerProvider(resource=resource))
        tracer_provider = trace.get_tracer_provider()

        otlp_exporter = OTLPSpanExporter(endpoint=self.endpoint, headers=self.headers)
        span_processor = BatchSpanProcessor(otlp_exporter)
        tracer_provider.add_span_processor(span_processor)

        self._tracer = trace.get_tracer(__name__)
        self.logger.info(f"OTLPExporter initialized. Endpoint: {self.endpoint}, Service: {self.service_name}")

    def export(self, span: Dict[str, Any]):
        """Exports a single span.

        Args:
            span: A dictionary representing the span to be exported.
        """
        if not self._tracer:
            self.logger.warning("OTLPExporter not initialized, skipping export.")
            return

        with self._tracer.start_as_current_span(span.get('name', 'unknown_span')) as otel_span:
            otel_span.set_status(
                trace.Status(
                    trace.StatusCode.OK if span.get('status') == 'ok' else trace.StatusCode.ERROR
                )
            )

            # Map standard attributes
            attributes_to_set = {
                'span.id': span.get('span_id'),
                'trace.id': span.get('trace_id'),
                'parent.id': span.get('parent_span_id'),
                'start_time': span.get('start_time_ns'),
                'end_time': span.get('end_time_ns'),
                'duration_ms': span.get('duration_ms'),
                'process.id': str(span.get('process_id')),
                'hostname': span.get('hostname'),
            }

            # Add tags and logs as attributes
            for key, value in span.get('tags', {}).items():
                attributes_to_set[f"tag.{key}"] = str(value)

            for log_entry in span.get('logs', []):
                # Assuming log entries are dicts with a 'message' key
                if 'message' in log_entry:
                    attributes_to_set[f"log.message"] = log_entry['message']
                # Add other log fields as attributes
                for key, value in log_entry.items():
                    if key != 'message':
                        attributes_to_set[f"log.{key}"] = str(value)

            otel_span.set_attributes(attributes_to_set)

    def close(self):
        """Flushes and shuts down the exporter."""
        if not self._tracer:
            return

        try:
            tracer_provider = trace.get_tracer_provider()
            # flush() is part of the processor, so we shutdown the provider to ensure it's called.
            tracer_provider.shutdown()
            self.logger.info("OTLPExporter shut down successfully.")
        except Exception as e:
            self.logger.error(f"Error shutting down OTLPExporter: {e}")
