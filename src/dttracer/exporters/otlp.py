"""OTLP (OpenTelemetry Protocol) exporter for spans."""
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.resources import Resource
from .base import BaseExporter
from ..span import Span
from ..settings import SETTINGS


class OTLPExporter(BaseExporter):
    """Exports spans using the OpenTelemetry Protocol (OTLP)."""

    def __init__(self, endpoint: str, headers: dict | None = None):
        """Initialize the OTLP exporter.

        Args:
            endpoint: The OTLP endpoint URL.
            headers: A dictionary of headers to include in requests.
        """
        self.endpoint = endpoint
        self.headers = headers or {}

        # Configure OpenTelemetry
        self._resource = Resource(attributes={
            "service.name": SETTINGS.get('service_name', 'dttracer')
        })
        self._tracer_provider = TracerProvider(resource=self._resource)
        trace.set_tracer_provider(self._tracer_provider)

        self._otlp_exporter = OTLPSpanExporter(
            endpoint=endpoint,
            headers=self.headers
        )
        self._span_processor = BatchSpanProcessor(self._otlp_exporter)
        self._tracer_provider.add_span_processor(self._span_processor)
        self._tracer = trace.get_tracer(__name__)

    def _convert_span(self, span: Span) -> trace.Span:
        """Convert an internal Span object to an OpenTelemetry Span."""
        # Start a parent span to represent the entire operation
        otel_span = self._tracer.start_span(
            name=span.operation_name,
            kind=trace.SpanKind.INTERNAL,
            start_time=span.start_time,
        )

        # Set attributes
        for key, value in span.tags.items():
            otel_span.set_attribute(key, value)

        # Add events for logs
        for log_entry in span.logs:
            otel_span.add_event(
                name=log_entry.get('event', 'log'),
                attributes=log_entry,
                timestamp=log_entry.get('timestamp'),
            )

        # End the span
        otel_span.end(end_time=span.end_time)
        return otel_span

    async def export(self, span: Span):
        """Export a span using the OTLP exporter."""
        self._convert_span(span)
        # The BatchSpanProcessor handles sending spans in the background.
        # For a more controlled flush, we could call `force_flush()`
        # or `shutdown()` on the tracer provider.

    async def close(self):
        """Shut down the tracer provider and export any remaining spans."""
        # This ensures all buffered spans are sent before shutdown.
        self._tracer_provider.shutdown()
