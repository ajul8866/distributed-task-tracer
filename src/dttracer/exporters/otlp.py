import opentelemetry.exporter.otlp.proto.grpc.trace_exporter as otlp_grpc_exporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.resources import SERVICE_NAME, Resource

from .base import BaseExporter
from ..span import Span
from ..tracer import SpanKind


class OTLPExporter(BaseExporter):
    def __init__(self, endpoint: str, service_name: str):
        self._service_name = service_name
        self._otlp_exporter = otlp_grpc_exporter.OTLPSpanExporter(endpoint=endpoint)
        trace_provider = TracerProvider(resource=Resource(attributes={SERVICE_NAME: service_name}))
        span_processor = BatchSpanProcessor(self._otlp_exporter)
        trace_provider.add_span_processor(span_processor)
        self._tracer = trace_provider.get_tracer(__name__)

    def export(self, span: Span):
        # Map span kinds
        kind_map = {
            SpanKind.INTERNAL: "INTERNAL",
            SpanKind.CLIENT: "CLIENT",
            SpanKind.SERVER: "SERVER",
            SpanKind.PRODUCER: "PRODUCER",
            SpanKind.CONSUMER: "CONSUMER",
        }
        otel_kind = getattr(opentelemetry.trace.SpanKind, kind_map.get(span.kind, "INTERNAL"))

        # Prepare attributes, treating 'service.name' as a special resource attribute
        attributes = {k: v for k, v in span.attributes.items() if k != 'service.name'}

        # Start and end the OTLP span
        with self._tracer.start_as_current_span(
            span.operation_name,
            kind=otel_kind,
            start_time=span.start_time,
            attributes=attributes,
        ) as otel_span:
            otel_span.set_status(
                opentelemetry.trace.Status(
                    status_code=opentelemetry.trace.StatusCode.ERROR
                    if span.error
                    else opentelemetry.trace.StatusCode.OK
                )
            )
            otel_span.end(end_time=span.end_time)
