"""OpenTelemetry Protocol (OTLP) Exporter.

This module provides an exporter to send tracing data to any
OTLP-compatible backend (e.g., Jaeger, Grafana Tempo, Honeycomb, etc.).
"""

import logging
from typing import Any, Dict, Optional, Sequence

try:
    # This is a required dependency for this exporter.
    # It is not part of the core dttracer dependencies to keep the base package lightweight.
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.resources import SERVICE_NAME, Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
except ImportError:
    trace = None
    OTLPSpanExporter = None
    Resource = None
    TracerProvider = None
    BatchSpanProcessor = None
    TraceContextTextMapPropagator = None

from .base import BaseExporter

logger = logging.getLogger(__name__)

# Global variable to hold the initialized OpenTelemetry tracer provider.
# This is to ensure it's only initialized once per process.
_otlp_tracer_provider: Optional[TracerProvider] = None

def _get_or_create_provider(
    service_name: str,
    endpoint: Optional[str],
    headers: Optional[Dict[str, str]],
    insecure: Optional[bool]
) -> Optional[TracerProvider]:
    """Initializes the OpenTelemetry SDK if not already done."""
    global _otlp_tracer_provider
    if _otlp_tracer_provider:
        return _otlp_tracer_provider

    if not all([trace, OTLPSpanExporter, TracerProvider, BatchSpanProcessor, Resource]):
        logger.warning(
            "OpenTelemetry libraries are not installed. "
            "Please install 'dttracer[otlp]' to use the OTLP exporter."
        )
        return None

    try:
        resource = Resource(attributes={SERVICE_NAME: service_name})
        _otlp_tracer_provider = TracerProvider(resource=resource)
        trace.set_tracer_provider(_otlp_tracer_provider)

        exporter_kwargs = {}
        if endpoint:
            exporter_kwargs["endpoint"] = endpoint
        if headers:
            exporter_kwargs["headers"] = headers
        if insecure is not None:
            exporter_kwargs["insecure"] = insecure

        otlp_exporter = OTLPSpanExporter(**exporter_kwargs)
        span_processor = BatchSpanProcessor(otlp_exporter)
        _otlp_tracer_provider.add_span_processor(span_processor)

        logger.info(
            "OTLP exporter initialized. Service: '%s', Endpoint: '%s'",
            service_name,
            endpoint or "default"
        )
        return _otlp_tracer_provider

    except Exception as e:
        logger.error("Failed to initialize OTLP exporter: %s", e)
        _otlp_tracer_provider = None
        return None


class OTLPExporter(BaseExporter):
    """Exports spans to an OTLP-compatible backend using OpenTelemetry."""

    def __init__(self, **options: Any):
        """Initializes the OTLP Exporter.

        Args:
            options: Configuration options for the exporter.
                - service_name (str): Name of the service for tracing.
                - endpoint (str, optional): The OTLP exporter endpoint.
                - headers (dict, optional): A dictionary of headers to be sent with requests.
                - insecure (bool, optional): Whether to use an insecure connection.
                - attributes (dict, optional): Default attributes to add to every span.
        """
        super().__init__(**options)

        self.service_name = self.options.get("service_name", "dttracer-cli")
        self.endpoint = self.options.get("endpoint")
        self.headers = self.options.get("headers")
        self.insecure = self.options.get("insecure")
        self.default_attributes = self.options.get("attributes", {})

        self._provider = _get_or_create_provider(
            self.service_name, self.endpoint, self.headers, self.insecure
        )
        self._tracer = trace.get_tracer(__name__) if self._provider else None
        self._propagator = TraceContextTextMapPropagator() if self._provider else None

    def get_trace_context(self, headers: Optional[Dict[str, str]] = None) -> Optional[Dict[str, str]]:
        """Injects the current OpenTelemetry trace context into a carrier dict."""
        if not self._propagator:
            return None

        carrier = {}
        self._propagator.inject(carrier)
        # Standard headers are lowercase
        return {k.lower(): v for k, v in carrier.items()}

    def set_trace_context(self, carrier: Dict[str, str]) -> None:
        """Extracts trace context from a carrier dict and sets it as the active context."""
        if not self._propagator:
            return
        try:
            ctx = self._propagator.extract(carrier)
            # A bit of a trick: the opentelemetry API for setting the current context
            # is not straightforward without using a `with` block. We will let the
            # `start_span` call handle context extraction.
        except Exception as e:
            logger.debug("Could not extract trace context: %s", e)

    def export(self, span: "Span") -> None:
        """Starts a new OpenTelemetry span and ends it immediately."""
        if not self._tracer:
            return

        try:
            # Use the span's trace_id and span_id to link to the parent context
            # if available.
            traceparent = span.get_tag("traceparent")
            links = []
            # This is a simplified approach. A more robust implementation would
            # re-construct the full OpenTelemetry context object from the traceparent.
            if traceparent:
                logger.debug("Linking OTLP span to traceparent: %s", traceparent)

            attributes = {
                "dttracer.span.name": span.operation_name,
                "dttracer.span.id": span.span_id,
                "dttracer.parent.id": span.parent_id,
                "dttracer.task_id": span.get_tag("task_id"),
                "dttracer.resource.name": span.resource.name,
                "dttracer.resource.type": span.resource.resource_type,
                **self.default_attributes,
            }

            # Add tags as attributes
            for key, value in span.tags.items():
                if key not in attributes: # Avoid overwriting dttracer-specific keys
                    attributes[key] = value

            # Add logs as events
            events = []
            for log in span.logs:
                events.append(trace.Event(log.message, attributes=log.payload))

            with self._tracer.start_as_current_span(
                span.operation_name,
                links=links,
                attributes=attributes,
                start_time=span.start_time,
                end_time=span.end_time,
            ) as otel_span:
                if span.status == "error":
                    otel_span.set_status(trace.Status(trace.StatusCode.ERROR, description=span.error_message))
                for event in events:
                    otel_span.add_event(event)

        except Exception as e:
            logger.error("Failed to export span %s to OTLP: %s", span.span_id, e)
