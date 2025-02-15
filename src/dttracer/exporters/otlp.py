from .base import BaseExporter
import time
from typing import Dict, Any

try:
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.exporter.otlp.proto.grpc.exporter import OTLPSpanExporter
    OTLP_AVAILABLE = True
except ImportError:
    OTLP_AVAILABLE = False


class OTLPExporter(BaseExporter):
    def __init__(self, endpoint: str, service_name: str, headers: Dict[str, str] = None):
        super().__init__()
        if not OTLP_AVAILABLE:
            raise ImportError("OpenTelemetry libraries are not installed. Please install 'opentelemetry-api' and 'opentelemetry-exporter-otlp-proto-grpc'")
        
        self.service_name = service_name
        self.endpoint = endpoint
        self.headers = headers or {}

        trace.set_tracer_provider(TracerProvider())
        self.tracer = trace.get_tracer(self.service_name)
        
        otlp_exporter = OTLPSpanExporter(
            endpoint=self.endpoint,
            headers=self.headers,
        )
        
        span_processor = BatchSpanProcessor(otlp_exporter)
        trace.get_tracer_provider().add_span_processor(span_processor)

    def export(self, span_data: Dict[str, Any]) -> None:
        """
        Exports a span to the configured OTLP endpoint.

        Args:
            span_data: A dictionary containing the span's information.
        """
        start_time = span_data.get('start_timestamp')
        end_time = span_data.get('end_timestamp')
        if start_time is None or end_time is None:
            # Cannot process span without timing info
            return

        # Convert nanoseconds to OpenTelemetry's expected unit (nanoseconds from epoch)
        start_ns = int(start_time)
        end_ns = int(end_time)

        attributes = {
            'dttracer.span.kind': span_data.get('kind', 'internal'),
            'dttracer.status': span_data.get('status', 'ok'),
            'service.name': self.service_name,
        }
        
        # Add all other key-value pairs as attributes, ignoring complex ones
        for key, value in span_data.items():
            if isinstance(value, (str, int, float, bool)):
                attributes[key] = value
            elif value is not None:
                attributes[key] = str(value)

        with self.tracer.start_as_current_span(span_data['name'], start_time=start_ns) as span:
            span.set_end_time(end_ns)
            span.set_attributes(attributes)
            if span_data.get('status') == 'error' and span_data.get('message'):
                span.record_exception(Exception(span_data['message']))
                span.set_status(trace.Status(trace.StatusCode.ERROR))

    def close(self) -> None:
        """
        Flushes any remaining spans and shuts down the OpenTelemetry SDK.
        """
        trace.get_tracer_provider().shutdown()
