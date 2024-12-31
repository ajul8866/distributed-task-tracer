"""Context management for distributed tracing."""
import os
from typing import Optional

from .settings import CONTEXT_HEADER_NAME


class SpanContext:
    """Holds the context for a specific trace."""

    def __init__(self, trace_id: str, span_id: str) -> None:
        self.trace_id = trace_id
        self.span_id = span_id

    def to_header(self) -> str:
        """Serialize the context for transport in headers."""
        return f"{self.trace_id}-{self.span_id}"

    @classmethod
    def from_header(cls, header: str) -> "SpanContext":
        """Deserialize the context from a header."""
        try:
            trace_id, span_id = header.split("-", 1)
            return cls(trace_id, span_id)
        except ValueError:
            # Fallback for malformed headers
            return cls("unknown", "unknown")


class _ContextVar:
    """A thread-safe context variable to hold the current span."""
    # For now, we can use a simple module-level variable.
    # In a real-world scenario, we might use contextvars (Python 3.7+)
    # or a threading.local() to ensure isolation across threads.

    def __init__(self):
        self._value = None

    def set(self, span):
        self._value = span

    def get(self):
        return self._value

    def clear(self):
        self._value = None


# Global instance for managing the current span
context = _ContextVar()


def get_current_context() -> Optional[SpanContext]:
    """Get the trace context from the current environment."""
    span = context.get()
    if span:
        return span.context

    # Fallback to environment variable (e.g., for subprocesses)
    header = os.getenv(CONTEXT_HEADER_NAME.upper().replace("-", "_"))
    if header:
        return SpanContext.from_header(header)

    return None


def inject_headers(headers: dict) -> None:
    """Inject the current trace context into a dictionary of headers."""
    current_context = get_current_context()
    if current_context:
        headers[CONTEXT_HEADER_NAME] = current_context.to_header()
