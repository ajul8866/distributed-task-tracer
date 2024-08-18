"""Context management for dttracer.

This module provides a thread-local context for managing the current
trace and span IDs. This allows for automatic context propagation
within a single process, making manual instrumentation easier.
"""

import contextlib
import threading
import uuid
from typing import Generator, Optional

# A thread-local storage for context data
_context_local = threading.local()


class SpanContext:
    """Represents the context for a trace and a specific span within it."""

    def __init__(self, trace_id: Optional[str] = None, span_id: Optional[str] = None):
        self.trace_id = trace_id or str(uuid.uuid4())
        self.span_id = span_id or str(uuid.uuid4())

    def __repr__(self) -> str:
        return f"SpanContext(trace_id='{self.trace_id}', span_id='{self.span_id}')"

    @classmethod
    def from_headers(cls, headers: dict) -> 'SpanContext':
        """Extracts a SpanContext from a dictionary of headers."""
        trace_id = headers.get('x-trace-id')
        span_id = headers.get('x-parent-span-id')
        if trace_id:
            return cls(trace_id=trace_id, span_id=span_id)
        return cls()

    def to_headers(self) -> dict:
        """Serializes the SpanContext into a dictionary of headers."""
        return {
            'x-trace-id': self.trace_id,
            'x-parent-span-id': self.span_id,
        }


def get_current_context() -> Optional[SpanContext]:
    """Returns the current SpanContext from thread-local storage."""
    return getattr(_context_local, 'context', None)


def set_current_context(context: SpanContext) -> None:
    """Sets the current SpanContext in thread-local storage."""
    _context_local.context = context


@contextlib.contextmanager
def start_span_context(name: str) -> Generator[SpanContext, None, None]:
    """A context manager to manage the lifecycle of a span.

    It creates a new SpanContext, setting it as the current active
    context. If a parent context already exists, the new context will
    inherit its trace_id.

    Args:
        name: A descriptive name for the new span.

    Yields:
        The newly created SpanContext.
    """
    parent_context = get_current_context()

    if parent_context:
        new_context = SpanContext(trace_id=parent_context.trace_id)
    else:
        new_context = SpanContext()
    
    set_current_context(new_context)
    try:
        yield new_context
    finally:
        # In a real implementation, this would send the span data.
        # Here, we just restore the parent context.
        set_current_context(parent_context)
