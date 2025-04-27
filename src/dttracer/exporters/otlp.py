"""OTLP Exporter for sending trace data to an OpenTelemetry Collector."""
import os
from typing import List, Optional

# opentelemetry-exporter-otlp is an optional dependency.
# We check for its presence and raise an ImportError if it's used without being installed.
try:
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
        OTLPSpanExporter,
    )
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.sdk.trace.sampling import ALWAYS_ON
except ImportError as e:  # pragma: no cover
    trace = None
    OTLPSpanExporter = None  # type: ignore
    Resource = None  # type: ignore
    TracerProvider = None  # type: ignore
    BatchSpanProcessor = None  # type: ignore
    ALWAYS_ON = None  # type: ignore

    # Define a custom ImportError with a helpful message.
    class OTLPDependencyMissingError(ImportError):
        pass

    raise OTLPDependencyMissingError(
        "The OTLP exporter requires the 'opentelemetry-exporter-otlp' package. "
        "Please install it with `pip install distributed-task-tracer[otlp]`."
    ) from e

from ..span import Span
from .base import Exporter


class OTLPExporter(Exporter):
    """Exports trace data to an OTLP-compatible endpoint.

    This exporter uses the OpenTelemetry SDK to configure a tracer
    and send spans in OTLP format.
    """

    def __init__(
        self,
        endpoint: Optional[str] = None,
        service_name: Optional[str] = None,
        insecure: Optional[bool] = None,
        headers: Optional[dict] = None,
    ):
        """Initializes the OTLP Exporter.

        Args:
            endpoint: The OTLP endpoint (e.g., 'http://localhost:4317').
                      Defaults to the `OTLP_EXPORTER_ENDPOINT` environment variable.
            service_name: The name of the service generating traces.
                          Defaults to the `OTLP_SERVICE_NAME` environment variable.
            insecure: Whether to use an insecure connection. Defaults to
                      the `OTLP_EXPORTER_INSECURE` environment variable.
            headers: A dictionary of headers to send with the request.
                     Defaults to the `OTLP_EXPORTER_HEADERS` environment variable
                     as a comma-separated list of key=value pairs.
        """
        if not all(
            [
                trace,
                OTLPSpanExporter,
                Resource,
                TracerProvider,
                BatchSpanProcessor,
                ALWAYS_ON,
            ]
        ):  # pragma: no cover
            raise ImportError(
                "OpenTelemetry libraries not found. "
                "Install with `pip install distributed-task-tracer[otlp]`."
            )

        self.endpoint = endpoint or os.getenv("OTLP_EXPORTER_ENDPOINT")
        self.service_name = service_name or os.getenv("OTLP_SERVICE_NAME", "dttracer")
        self.headers = headers or self._parse_headers(os.getenv("OTLP_EXPORTER_HEADERS"))
        
        # The 'insecure' flag should be a boolean.
        if insecure is None:
            insecure_str = os.getenv("OTLP_EXPORTER_INSECURE", "false").lower()
            self.insecure = insecure_str in ("true", "1", "t")
        else:
            self.insecure = insecure

        if not self.endpoint:
            raise ValueError(
                "OTLP endpoint not configured. Set the `OTLP_EXPORTER_ENDPOINT` "
                "environment variable or pass it to the constructor."
            )

        self._setup_otlp()

    def _parse_headers(self, headers_str: Optional[str]) -> Optional[dict]:
        """Parses headers from a comma-separated string."""
        if not headers_str:
            return None
        headers = {}
        for part in headers_str.split(","):
            key, value = part.split("=", 1)
            headers[key.strip()] = value.strip()
        return headers

    def _setup_otlp(self):
        """Configures the OpenTelemetry tracer provider and exporter."""
        # Set up a resource to identify the service.
        resource = Resource(attributes={"service.name": self.service_name})

        # Configure the OTLP exporter.
        # The exporter can be configured for HTTP/JSON or gRPC.
        # We'll use the gRPC exporter by default.
        otlp_exporter = OTLPSpanExporter(
            endpoint=self.endpoint,
            insecure=self.insecure,
            headers=self.headers,
        )

        # Set up a trace provider with a batch span processor.
        trace.set_tracer_provider(
            TracerProvider(
                sampler=ALWAYS_ON,
                resource=resource,
            )
        )
        trace.get_tracer_provider().add_span_processor(
            BatchSpanProcessor(otlp_exporter)
        )

        # Get a tracer for the application.
        self.tracer = trace.get_tracer(__name__)

    def export(self, spans: List[Span]) -> None:
        """Processes a list of local Span objects and sends them via OTLP.

        Args:
            spans: A list of dttracer Span objects to export.
        """
        if not self.tracer:
            # This case should not be reachable due to checks in __init__
            print("OTLP Tracer not initialized. Cannot export spans.")
            return

        with self.tracer.start_as_current_span("dttrace-batch") as parent_span:
            for local_span in spans:
                # Convert local Span attributes to a dictionary for OpenTelemetry.
                attributes = {
                    "dttracer.task_name": local_span.task_name,
                    "dttracer.status": local_span.status.value,
                    **local_span.tags,
                }
                if local_span.payload:
                    attributes["dttracer.payload"] = str(local_span.payload)

                # Create an OpenTelemetry span for each local span.
                # Start the span and set its attributes.
                with self.tracer.start_as_current_span(
                    local_span.operation_name, attributes=attributes
                ) as otlp_span:
                    # Add logs as events.
                    for log_entry in local_span.logs:
                        otlp_span.add_event(
                            name="log",
                            attributes={
                                "level": log_entry.level,
                                "message": log_entry.message,
                            },
                        )
                    # The end of the `with` block automatically closes the span.
            # The spans are sent by the BatchSpanProcessor when it is flushed,
            # which typically happens at the end of the application or when
            # configured. For this exporter, we rely on the SDK's lifecycle management.
