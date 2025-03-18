import logging
from typing import Optional, Dict, Any

try:
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter as GRPCOTLPSpanExporter
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter as HTTPOTLPSpanExporter
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.sdk.resources import SERVICE_NAME, Resource
    from opentelemetry.propagate import inject, extract
    from opentelemetry.context import get_current, attach, detach
except ImportError:
    trace = None
    OTLPSpanExporter = None
    BatchSpanProcessor = None
    Resource = None
    inject = None
    extract = None
    get_current = None
    attach = None
    detach = None

from .base import Exporter
from ..span import Span as DTTracerSpan
from ..settings import settings

log = logging.getLogger(__name__)


class OTLPExporter(Exporter):
    """Exports trace data to an OpenTelemetry-compatible backend using OTLP."""

    def __init__(self, endpoint: Optional[str] = None, headers: Optional[Dict[str, Any]] = None, service_name: Optional[str] = None):
        if trace is None:
            raise ImportError(
                "OpenTelemetry library is not installed. "
                "Please install it with `pip install opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp`"
            )
        self.service_name = service_name or settings.SERVICE_NAME
        self.endpoint = endpoint or settings.OTLP_EXPORTER_ENDPOINT
        self.headers = headers or settings.OTLP_EXPORTER_HEADERS

        self._setup_telemetry()
        self._tracer_provider = TracerProvider(resource=Resource.create({SERVICE_NAME: self.service_name}))
        self._tracer = self._tracer_provider.get_tracer(__name__)
        
        self._span_processor = BatchSpanProcessor(self._exporter)
        self._tracer_provider.add_span_processor(self._span_processor)
        log.info(f"OTLP exporter initialized for service '{self.service_name}', sending to {self.endpoint}")

    def _setup_telemetry(self):
        if self.endpoint.startswith("http://") or self.endpoint.startswith("https://"):
            log.debug("Using HTTP exporter.")
            self._exporter = HTTPOTLPSpanExporter(endpoint=self.endpoint, headers=self.headers)
        else:
            log.debug("Using gRPC exporter.")
            self._exporter = GRPCOTLPSpanExporter(endpoint=self.endpoint, headers=self.headers, insecure=self.endpoint.startswith("grpc://"))

    def export(self, span: DTTracerSpan):
        """Converts a DTTracer Span to an OTel Span and sends it via the OTel SDK."""
        if not self._tracer:
            log.warning("OTLP exporter not properly initialized, cannot export span.")
            return

        # Ensure context is propagated to the new span
        otel_context = extract(span.context.get_carrier())
        token = attach(otel_context)

        try:
            with self._tracer.start_as_current_span(span.name) as otel_span:
                # Copy attributes
                for key, value in span.attributes.items():
                    otel_span.set_attribute(key, value)

                # Copy events
                for event in span.events:
                    otel_span.add_event(name=event.name, attributes=event.attributes, timestamp=int(event.timestamp * 1e9))

                # Set status if available
                if span.error_message:
                    otel_span.set_status(trace.Status(trace.StatusCode.ERROR, description=span.error_message))
                else:
                    otel_span.set_status(trace.Status(trace.StatusCode.OK))
        finally:
            detach(token)

    def close(self):
        """Flushes and shuts down the OTLP exporter."""
        if self._span_processor:
            self._span_processor.shutdown()
        log.info("OTLP exporter closed.")
