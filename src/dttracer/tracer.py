"""Core tracing logic to create and manage spans."""

import uuid
import time
import threading
import atexit
from typing import Dict, Optional, Any

from .context import Context, get_current_context, set_current_context
from .span import Span
from .settings import get_settings
from .transport import HttpTransport, UdpTransport, TransportError


class Tracer:
    """The main tracer class responsible for creating, managing, and exporting spans."""

    def __init__(self):
        self._spans: Dict[str, Span] = {}
        self._lock = threading.Lock()
        self._transport = self._init_transport()
        # Register flush_and_close to be called on interpreter exit
        atexit.register(self.flush_and_close)

    def _init_transport(self):
        """Initializes the transport based on settings."""
        settings = get_settings()
        transport_type = settings.transport_type.lower()
        if transport_type == "http":
            return HttpTransport()
        elif transport_type == "udp":
            return UdpTransport()
        else:
            raise ValueError(f"Unknown transport type: {transport_type}")

    def start_span(
        self,
        operation_name: str,
        parent_span: Optional[Span] = None,
        tags: Optional[Dict[str, Any]] = None,
    ) -> Span:
        """Starts a new span.

        Args:
            operation_name: The name of the operation being traced.
            parent_span: The parent span if this is a child operation.
            tags: A dictionary of tags to attach to the span.

        Returns:
            The newly created and started Span object.
        """
        context = get_current_context()
        trace_id = context.trace_id if context else str(uuid.uuid4())
        parent_span_id = parent_span.span_id if parent_span else context.span_id

        new_span = Span(
            trace_id=trace_id,
            parent_span_id=parent_span_id,
            operation_name=operation_name,
            tags=tags,
        )

        with self._lock:
            self._spans[new_span.span_id] = new_span

        # Update the context for the current thread
        set_current_context(Context(trace_id=trace_id, span_id=new_span.span_id))
        return new_span

    def finish_span(self, span: Span, error: Optional[Exception] = None):
        """Finishes a span and schedules it for export.

        Args:
            span: The span to finish.
            error: An optional exception object if the operation failed.
        """
        span.finish(error)

        # In a real system, this would be sent to a background queue to avoid blocking.
        # For this example, we send it directly.
        try:
            self._transport.send(span.serialize())
        except TransportError as e:
            print(f"dttracer: Failed to send span: {e}") # Placeholder for proper logging

        with self._lock:
            self._spans.pop(span.span_id, None)

    def flush_and_close(self):
        """Ensures all buffered spans are sent and closes the transport."""
        # This is a simple implementation. A robust version would handle in-flight spans.
        print("dttracer: Flushing and closing tracer.")
        if hasattr(self, '_transport'):
            self._transport.close()


# A global tracer instance
_global_tracer: Optional[Tracer] = None
_tracer_lock = threading.Lock()


def get_tracer() -> Tracer:
    """Returns a singleton tracer instance."""
    global _global_tracer
    if _global_tracer is None:
        with _tracer_lock:
            if _global_tracer is None:
                _global_tracer = Tracer()
    return _global_tracer
