"""OpenTelemetry Protocol (OTLP) exporter."""

import logging
from typing import Any, Dict, List, Optional

try:
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.resources import SERVICE_NAME, Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
except ImportError:
    # This is to allow the application to run without opentelemetry installed
    # if the user does not intend to use this exporter.
    trace = None
    OTLPSpanExporter = None
    TracerProvider = None
    BatchSpanProcessor = None
    Resource = None
    SERVICE_NAME = None

from dttracer.logger import logger
from dttracer.exporters.base import BaseExporter
from dttracer.settings import SETTINGS
from dttracer.span import Span


class OtlpExporter(BaseExporter):
    """Exports spans to an OTLP-compatible backend (e.g., Jaeger, Tempo)."""

    def __init__(self, endpoint: Optional[str] = None, service_name: Optional[str] = None):
        if trace is None:
            logger.error(
                "OpenTelemetry library is not installed. "
                "To use the OtlpExporter, please install 'opentelemetry-api', "
                "'opentelemetry-sdk', and 'opentelemetry-exporter-otlp-proto-grpc'."
            )
            raise ImportError("OpenTelemetry library not found.")

        super().__init__()
        self.endpoint = endpoint or "http://localhost:4317"
        self.service_name = service_name or "dttracer-default-service"
        self._otlp_exporter = None
        self._tracer_provider = None
        self._tracer = None
        self._is_configured = False
        self._setup_exporter()

    def _setup_exporter(self) -> None:
        """Initializes the OTLP exporter and tracer provider."""
        try:
            self._otlp_exporter = OTLPSpanExporter(endpoint=self.endpoint, insecure=True)
            resource = Resource(attributes={SERVICE_NAME: self.service_name})
            self._tracer_provider = TracerProvider(resource=resource)
            span_processor = BatchSpanProcessor(self._otlp_exporter)
            self._tracer_provider.add_span_processor(span_processor)
            trace.set_tracer_provider(self._tracer_provider)
            self._tracer = trace.get_tracer(__name__)
            self._is_configured = True
            logger.info(
                f"OTLP exporter configured successfully. Endpoint: {self.endpoint}, Service: {self.service_name}"
            )
        except Exception as e:
            logger.error(f"Failed to configure OTLP exporter: {e}")
            self._is_configured = False
            raise

    def export(self, span: Span) -> None:
        """Exports a single span to the OTLP backend."""
        if not self._is_configured or self._tracer is None:
            logger.warning("OTLP exporter is not configured. Skipping export.")
            return

        try:
            # Convert dttracer.Span to OpenTelemetry span attributes
            attributes = {
                "dttracer.span.name": span.name,
                "dttracer.span.kind": span.kind.value if span.kind else "INTERNAL",
                "dttracer.span.service": span.service,
                "dttracer.span.resource": span.resource,
                # NOTE: OpenTelemetry has its own status model. This is a simplified mapping.
                # For better mapping, we might need more sophisticated logic or use Status objects.
                "dttracer.span.status_code": str(span.status_code.value),
                "dttracer.span.status_message": span.status_message or "",
            }
            if span.tags:
                for key, value in span.tags.items():
                    attributes[f"dttracer.tag.{key}"] = str(value)

            with self._tracer.start_as_current_span(
                span.operation_name, kind=self._map_kind(span.kind)
            ) as otel_span:
                otel_span.set_attributes(attributes)
                otel_span.set_status(
                    trace.Status(
                        code=self._map_status_code(span.status_code),
                        description=span.status_message,
                    )
                )

                # Convert logs to OpenTelemetry Events
                for log in span.logs:
                    attributes = {"log.message": log.message, "log.level": log.level.name}
                    if log.payload:
                        attributes.update({f"log.payload.{k}": str(v) for k, v in log.payload.items()})
                    otel_span.add_event(name="dttracer_log", attributes=attributes, timestamp=log.timestamp)

        except Exception as e:
            logger.error(f"Failed to export span {span.trace_id}:{span.id} via OTLP: {e}")

    def export_batch(self, spans: List[Span]) -> None:
        """Exports a batch of spans."""
        if not spans:
            return

        if not self._is_configured or self._tracer is None:
            logger.warning("OTLP exporter is not configured. Skipping batch export.")
            return

        logger.debug(f"Exporting a batch of {len(spans)} spans via OTLP.")
        for span in spans:
            self.export(span)
        # BatchSpanProcessor handles batching and sending on its own schedule.
        # To force a flush, we can call the tracer provider's force_flush.
        if self._tracer_provider:
            try:
                self._tracer_provider.force_flush()
            except Exception as e:
                logger.error(f"Failed to force flush OTLP spans: {e}")

    def _map_kind(self, dttracer_kind: Optional[str]) -> trace.SpanKind:
        """Maps dttracer span kind to OpenTelemetry SpanKind."""
        # dttracer's SpanKind is an enum in span.py
        from dttracer.span import SpanKind

        if dttracer_kind == SpanKind.CLIENT.value:
            return trace.SpanKind.CLIENT
        if dttracer_kind == SpanKind.SERVER.value:
            return trace.SpanKind.SERVER
        if dttracer_kind == SpanKind.PRODUCER.value:
            return trace.SpanKind.PRODUCER
        if dttracer_kind == SpanKind.CONSUMER.value:
            return trace.SpanKind.CONSUMER
        return trace.SpanKind.INTERNAL

    def _map_status_code(self, dttracer_status_code) -> trace.StatusCode:
        """Maps dttracer status code to OpenTelemetry StatusCode."""
        from dttracer.span import StatusCode

        if dttracer_status_code == StatusCode.OK:
            return trace.StatusCode.OK
        return trace.StatusCode.ERROR

    def close(self) -> None:
        """Shuts down the OpenTelemetry tracer provider."""
        if self._tracer_provider:
            logger.info("Shutting down OTLP exporter.")
            try:
                self._tracer_provider.shutdown()
            except Exception as e:
                logger.error(f"Failed to shutdown OTLP tracer provider: {e}")
            finally:
                self._is_configured = False