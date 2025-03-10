"""OTLP Exporter for sending traces to an OTLP-compatible backend."""

import logging
import os
from typing import Any, Dict, List, Optional

try:
    from opentelemetry import trace as opentelemetry_trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
        OTLPSpanExporter,
    )
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.semconv.resource import ResourceAttributes
except ImportError:
    # OTLP dependencies are optional
    opentelemetry_trace = None

from .base import BaseExporter, Span

logger = logging.getLogger(__name__)

# Customizing the resource attributes is key for good observability
DEFAULT_RESOURCE = Resource(
    attributes={
        ResourceAttributes.SERVICE_NAME: "dttracer",
        ResourceAttributes.SERVICE_VERSION: "0.1.0",  # TODO: Make this dynamic
    }
)


class OTLPExporter(BaseExporter):
    """Exports trace data in OTLP format to a compatible collector."""

    def __init__(
        self,
        endpoint: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None,
        insecure: Optional[bool] = None,
    ):
        """Initializes the OTLP Exporter.

        Args:
            endpoint: The OTLP endpoint to send spans to. Defaults to
                the OTEL_EXPORTER_OTLP_TRACES_ENDPOINT environment variable.
            headers: A dictionary of headers to send with each request. Defaults to
                the OTEL_EXPORTER_OTLP_HEADERS environment variable.
            insecure: Whether to use an insecure connection. Defaults to
                the OTEL_EXPORTER_OTLP_INSECURE environment variable.
        """
        if opentelemetry_trace is None:
            raise ImportError(
                "OpenTelemetry libraries are not installed. "
                "Install with `pip install dttracer[otel]`"
            )

        self.endpoint = endpoint or os.getenv(
            "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT", "http://localhost:4317"
        )
        # Handle headers from environment variable (e.g., "x-auth-token=abc123,x-tenant-id=xyz")
        env_headers = os.getenv("OTEL_EXPORTER_OTLP_HEADERS")
        env_headers_dict = {}
        if env_headers:
            for h in env_headers.split(","):
                key, value = h.split("=", 1)
                env_headers_dict[key.strip()] = value.strip()
        
        final_headers = {**(headers or {}), **env_headers_dict}

        self.insecure = (
            insecure
            if insecure is not None
            else os.getenv("OTEL_EXPORTER_OTLP_INSECURE", "false").lower() == "true"
        )

        logger.debug(
            "Initializing OTLPExporter with endpoint: %s, insecure: %s",
            self.endpoint,
            self.insecure,
        )

        self._provider = TracerProvider(resource=DEFAULT_RESOURCE)
        opentelemetry_trace.set_tracer_provider(self._provider)

        self._exporter = OTLPSpanExporter(
            endpoint=self.endpoint,
            headers=final_headers,
            insecure=self.insecure,
        )
        self._processor = BatchSpanProcessor(self._exporter)
        self._provider.add_span_processor(self._processor)
        self._tracer = opentelemetry_trace.get_tracer(__name__)

    def export(self, spans: List[Span]) -> None:
        """Exports a list of dttracer spans to the OTLP backend.

        This method converts dttracer.Span objects to OpenTelemetry spans.
        It assumes that if spans have parent-child relationships, they
        will be linked via trace_id and parent_span_id.
        """
        if not spans:
            return

        logger.info("Exporting %d spans to OTLP endpoint %s", len(spans), self.endpoint)

        # Group spans by trace_id for context handling
        span_contexts: Dict[str, Any] = {}
        
        # Sort spans to try and process parents before children
        spans.sort(key=lambda s: s.start_time)
        for dt_span in spans:
            ctx = span_contexts.get(dt_span.trace_id)
            if ctx is None:
                ctx = self._tracer.start_span(dt_span.operation_name)
                span_contexts[dt_span.trace_id] = ctx

            try:
                # Add tags as attributes
                for key, value in dt_span.tags.items():
                    ctx.set_attribute(key, value)
                
                # Add logs as events
                for log_entry in dt_span.logs:
                    ctx.add_event(
                        name=log_entry["level"],
                        attributes={"log.message": log_entry["message"]},
                        timestamp=log_entry["timestamp"]
                    )
                
                # Note: OTLP handles timestamp conversion via the SDK processor.
                # The processor reads the start/end times from the span object.
                ctx.set_start_time(dt_span.start_time)
                ctx.set_end_time(dt_span.end_time)
            except Exception as e:
                logger.error("Failed to process span %s: %s", dt_span.span_id, e)
                # End the span to ensure it's flushed even if partially formed
                ctx.end()
                continue
            else:
                ctx.end()

        logger.debug("Finished exporting %d spans.", len(spans))

    def close(self) -> None:
        """Flushes and shuts down the exporter."""
        if hasattr(self, "_processor"):
            logger.debug("Shutting down OTLP exporter processor.")
            self._processor.shutdown()
        if hasattr(self, "_provider"):
            self._provider.shutdown()
