"""Distributed context management for dttracer."""

import os
from typing import Optional
from dataclasses import dataclass, field

TRACE_ID_ENV_VAR = "DTTRACER_TRACE_ID"
SPAN_ID_ENV_VAR = "DTTRACER_SPAN_ID"
BAGGAGE_PREFIX = "DTTRACER_BAGGAGE_"


@dataclass(frozen=True)
class Context:
    """A trace context, containing a trace ID and a span ID."""
    trace_id: str
    span_id: Optional[str] = None
    baggage: dict = field(default_factory=dict)

    def to_headers(self) -> dict:
        """Serializes the context to a dictionary of headers."""
        headers = {"trace-id": self.trace_id}
        if self.span_id:
            headers["span-id"] = self.span_id
        # TODO: Serialize baggage items
        return headers

    @classmethod
    def from_headers(cls, headers: dict) -> "Context":
        """Deserializes the context from a dictionary of headers."""
        trace_id = headers.get("trace-id")
        span_id = headers.get("span-id")
        # TODO: Deserialize baggage items
        return cls(trace_id=trace_id, span_id=span_id)


_local_context: Optional[Context] = None


def set_current(context: Context) -> None:
    """Sets the current active context for the execution scope."""
    global _local_context
    _local_context = context


def get_current() -> Optional[Context]:
    """Retrieves the current active context."""
    # First, check for context in environment variables, set by the CLI proxy.
    if TRACE_ID_ENV_VAR in os.environ:
        trace_id = os.environ[TRACE_ID_ENV_VAR]
        span_id = os.environ.get(SPAN_ID_ENV_VAR)
        return Context(trace_id=trace_id, span_id=span_id)

    # Fallback to the in-memory context if available.
    return _local_context


def get_current_for_instrumentation() -> Optional[Context]:
    """Retrieves the current active context for instrumentation purposes.
    This function prioritizes the local thread/process context over environment
    variables to avoid inheriting a parent span's ID when starting a new, independent
    trace within the same process.
    """
    return _local_context


def clear() -> None:
    """Clears the current active context."""
    global _local_context
    _local_context = None
