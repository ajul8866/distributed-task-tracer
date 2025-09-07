import json
import socket
import logging
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest
from opentelemetry.proto.collector.trace.v1.trace_service_pb2_grpc import TraceServiceStub
import grpc

from .span import Span
from .settings import get_settings
from .context import _context_var

logger = logging.getLogger(__name__)


class TransportError(Exception):
    """Raised when a transport mechanism fails."""
    pass


class BaseTransport:
    """Abstract base class for trace transports."""

    def send(self, spans: list[Span]):
        raise NotImplementedError


class HTTPTransport(BaseTransport):
    """Sends spans over HTTP/HTTPS."""

    def __init__(self, endpoint: str):
        self.endpoint = endpoint

    def send(self, spans: list[Span]):
        try:
            import requests
        except ImportError:
            raise TransportError(
                "The 'requests' library is required for HTTPTransport."
            )

        try:
            response = requests.post(
                self.endpoint,
                data=json.dumps([s.to_dict() for s in spans]),
                headers={"Content-Type": "application/json"},
                timeout=5,
            )
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to send spans via HTTP: {e}")
            raise TransportError(e) from e


class OTLPGRPCTransport(BaseTransport):
    """Sends spans using gRPC with the OpenTelemetry Protocol (OTLP)."""

    def __init__(self, endpoint: str, headers: dict | None = None, insecure: bool = True):
        if not endpoint.startswith("http"):
            endpoint = f"https://{endpoint}"
        self.endpoint = endpoint
        self.headers = headers or {}
        self.channel = None
        self.stub = None
        self._connect(insecure)

    def _connect(self, insecure: bool):
        try:
            if insecure:
                self.channel = grpc.insecure_channel(self.endpoint)
            else:
                credentials = grpc.ssl_channel_credentials()
                self.channel = grpc.secure_channel(self.endpoint, credentials)
            self.stub = TraceServiceStub(self.channel)
        except Exception as e:
            logger.error(f"Failed to connect to gRPC endpoint {self.endpoint}: {e}")
            raise TransportError(e) from e

    def send(self, spans: list[Span]):
        if not self.stub:
            raise TransportError("gRPC client is not connected.")

        try:
            # This is a simplified example of converting a Span to an OTLP span.
            # A real implementation would need to map all fields.
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
                OTLPTraceExporter,
            )
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.trace.export import SpanExporter
            from opentelemetry.sdk.resources import Resource
            from opentelemetry.sdk.trace import ReadableSpan
            from opentelemetry.sdk.util.instrumentation import InstrumentationScope
            from opentelemetry.trace import SpanKind, Status, StatusCode
            import time
            from opentelemetry.util.types import Attributes

            # A minimal, mock span exporter to get the OTLP format.
            class MockExporter(SpanExporter):
                def __init__(self):
                    self.exported_spans = []

                def export(self, spans: list[ReadableSpan]):
                    self.exported_spans = spans
                    # Return a success result
                    from opentelemetry.sdk.trace.export import SpanExportResult
                    return SpanExportResult.SUCCESS

                def shutdown(self):
                    pass

            # We need an exporter to correctly serialize spans.
            exporter = OTLPTraceExporter(
                endpoint=self.endpoint, headers=self.headers, insecure=True
            )

            # Convert our custom Span objects to a format that OTLP exporter can handle.
            # This is a major simplification. A robust solution involves using the SDK.
            otlp_spans = []
            for span in spans:
                # Create a mock ReadableSpan
                otlp_span = ReadableSpan(
                    name=span.name,
                    context=span.context,
                    kind=SpanKind.INTERNAL,
                    parent_id=span.parent_id,
                    start_time=int(span.start_time * 1e9),
                    end_time=int(span.end_time * 1e9) if span.end_time else None,
                    status=Status(StatusCode.OK),
                    attributes=span.attributes,
                    events=[],
                    links=[],
                    resource=Resource.create(
                        {"service.name": get_settings().service_name}
                    ),
                    instrumentation_scope=InstrumentationScope(
                        name="dttracer", version="0.1.0"
                    ),
                )
                otlp_spans.append(otlp_span)

            # The OTLP exporter takes care of the conversion to the protobuf format.
            request = ExportTraceServiceRequest()
            # This is a bit of a hack to get the protobuf from the exporter.
            # A better way would be to use the SDK's SpanProcessor directly.
            exporter.export(otlp_spans)

            # The actual sending is handled by the stub's Export method.
            # The exporter client does not expose a low-level API to get the request object.
            # We will have to construct the request object manually.

            # Let's re-evaluate: instead of re-implementing the exporter, we can let it do its job.
            # The issue is that OTLPTraceExporter is designed to work with the OTel SDK.
            # We are bypassing the SDK.

            # A more direct approach for this custom implementation:
            from opentelemetry.proto.trace.v1.trace_pb2 import Span as ProtoSpan, ResourceSpans, ScopeSpans

            proto_resource_spans = ResourceSpans()
            proto_resource_spans.resource.attributes.add(
                key="service.name", value={'string_value': get_settings().service_name}
            )
            proto_scope_spans = proto_resource_spans.scope_spans.add()
            proto_scope_spans.scope.name = "dttracer"
            proto_scope_spans.scope.version = "0.1.0"

            for span in spans:
                proto_span = ProtoSpan(
                    trace_id=span.context.trace_id,
                    span_id=span.context.span_id,
                    parent_span_id=span.parent_id,
                    name=span.name,
                    kind=ProtoSpan.SpanKind.SPAN_KIND_INTERNAL,
                    start_time_unix_nano=int(span.start_time * 1e9),
                    end_time_unix_nano=int(span.end_time * 1e9) if span.end_time else None,
                )
                for k, v in span.attributes.items():
                    proto_span.attributes.add(key=k, value={'string_value': str(v)})
                proto_scope_spans.spans.append(proto_span)

            request.resource_spans.append(proto_resource_spans)
            self.stub.Export(request)

        except grpc.RpcError as e:
            logger.error(f"gRPC error while sending spans: {e.details()}")
            raise TransportError(e) from e
        except Exception as e:
            logger.error(f"Unexpected error sending spans via OTLP/gRPC: {e}")
            raise TransportError(e) from e

    def close(self):
        if self.channel:
            self.channel.close()


class TransportManager:
    """Manages and sends spans using the configured transport."""

    def __init__(self):
        self._transport = self._create_transport()

    def _create_transport(self) -> BaseTransport:
        settings = get_settings()
        try:
            if settings.exporter_type == "http":
                if not settings.collector_endpoint:
                    raise ValueError("collector_endpoint is required for HTTP exporter")
                return HTTPTransport(settings.collector_endpoint)
            elif settings.exporter_type == "otlp_grpc":
                if not settings.collector_endpoint:
                    raise ValueError("collector_endpoint is required for OTLP/gRPC exporter")
                return OTLPGRPCTransport(
                    endpoint=settings.collector_endpoint,
                    headers=settings.otlp_headers,
                    insecure=settings.otlp_insecure,
                )
            else:
                # Default or fall-back case, or when exporter is explicitly disabled
                return None
        except Exception as e:
            logger.error(f"Failed to initialize transport '{settings.exporter_type}': {e}")
            # Fallback to no-transport mode if initialization fails
            return None

    def send(self, spans: list[Span]):
        """Sends a list of spans using the configured transport.

        This method handles context propagation even if transport fails.
        """
        if not self._transport:
            logger.debug("No transport configured, skipping span send.")
            return

        # Preserve context around the send operation
        token = _context_var.set(spans[0].context if spans else None)
        try:
            self._transport.send(spans)
        except TransportError:
            # Logging is handled inside the transport classes.
            # We catch it here to prevent application crashes.
            pass
        except Exception as e:
            logger.critical(f"Unhandled exception in TransportManager.send: {e}")
        finally:
            # Ensure context is restored no matter what
            _context_var.reset(token)

    def close(self):
        if self._transport and hasattr(self._transport, "close"):
            self._transport.close()
