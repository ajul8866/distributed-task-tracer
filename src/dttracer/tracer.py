import contextlib
import contextvars
import logging
import uuid
from typing import Generator, Optional, Any, Dict

from .span import Span, SpanStatus

# Use contextvars to maintain a thread-local context for the active span.
# This is crucial for instrumenting applications that might use threading or async tasks.
_active_span_context: contextvars.ContextVar[Optional[Span]] = contextvars.ContextVar(
    'active_span', default=None
)

log = logging.getLogger(__name__)


class Tracer:
    """
    Manages the creation and lifecycle of Spans.

    This is the central component for instrumentation. It provides methods to
    create and manage spans, and handles the propagation of context
    using Python's contextvars.
    """

    def __init__(self, service_name: str):
        if not service_name:
            raise ValueError("Service name cannot be empty.")
        self.service_name = service_name
        self._spans: Dict[str, Span] = {}

    @property
    def active_span(self) -> Optional[Span]:
        """Gets the currently active span from the context."""
        return _active_span_context.get()

    def start_span(
        self,
        operation_name: str,
        parent: Optional[Span] = None,
        tags: Optional[Dict[str, Any]] = None,
    ) -> Span:
        """
        Starts a new span.

        If a parent is not explicitly provided, it will be inferred from the
        currently active span in the context.
        """
        if not operation_name:
            raise ValueError("Operation name for a span cannot be empty.")

        # Use the provided parent, or get the active span from the context.
        effective_parent = parent or self.active_span

        span = Span(
            trace_id=effective_parent.trace_id if effective_parent else str(uuid.uuid4()),
            span_id=str(uuid.uuid4()),
            parent_span_id=effective_parent.span_id if effective_parent else None,
            operation_name=operation_name,
            service_name=self.service_name,
            tags=tags or {},
        )
        self._spans[span.span_id] = span
        log.debug(
            "Started span: span_id=%s, trace_id=%s, parent_id=%s, operation='%s'",
            span.span_id,
            span.trace_id,
            span.parent_span_id,
            span.operation_name,
        )
        return span

    def finish_span(self, span: Span, status: SpanStatus = SpanStatus.OK):
        """Finishes a given span with an optional status."""
        if span.span_id not in self._spans:
            log.warning("Attempted to finish an unknown or already finished span: %s", span.span_id)
            return

        span.finish(status)
        log.debug(
            "Finished span: span_id=%s, operation='%s', duration_ms=%.2f",
            span.span_id,
            span.operation_name,
            span.duration_ms,
        )

    def _set_active_span(self, span: Optional[Span]) -> None:
        """Sets the given span as the active one in the current context."""
        _active_span_context.set(span)

    @contextlib.contextmanager
    def start_as_current_span(
        self,
        operation_name: str,
        tags: Optional[Dict[str, Any]] = None,
    ) -> Generator[Span, None, None]:
        """
        A context manager for creating and automatically managing a span.

        The new span becomes the active span for the duration of the `with` block.
        This is the preferred way to instrument code.

        Example:
            with tracer.start_as_current_span("my-operation") as span:
                # do some work
                span.set_tag("key", "value")
        """
        # The parent is automatically inferred from the current context.
        span = self.start_span(operation_name=operation_name, tags=tags)

        # Use a token to restore the previous active span when exiting the context.
        token = _active_span_context.set(span)
        try:
            yield span
        except Exception as e:
            # If an exception occurs, mark the span as an error and log it.
            span.set_tag("error", True)
            span.set_tag("error.message", str(e))
            self.finish_span(span, SpanStatus.ERROR)
            raise  # Re-raise the exception after recording it.
        finally:
            # Restore the previous active span.
            _active_span_context.reset(token)
            # If the block finished without an exception, mark the span as OK.
            if span.is_open():
                self.finish_span(span, SpanStatus.OK)

    def get_all_spans(self) -> list[Span]:
        """Returns a list of all spans created by this tracer instance."""
        return list(self._spans.values())
