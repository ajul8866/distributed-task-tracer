"""Context management for distributed tracing."""

import contextvars
import uuid
from typing import Any, Dict, Optional

# Global context variables
_current_span: contextvars.ContextVar[Optional[Dict[str, Any]]] = contextvars.ContextVar(
    "current_span", default=None
)

_trace_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "trace_id", default=None
)

_baggage: contextvars.ContextVar[Dict[str, str]] = contextvars.ContextVar(
    "baggage", default={}
)


def generate_trace_id() -> str:
    """Generate a new trace ID.

    Returns:
        A unique trace ID string.
    """
    return str(uuid.uuid4())


def generate_span_id() -> str:
    """Generate a new span ID.

    Returns:
        A unique span ID string.
    """
    return str(uuid.uuid4())


def get_trace_id() -> Optional[str]:
    """Get the current trace ID.

    Returns:
        The current trace ID or None if not set.
    """
    return _trace_id.get()


def set_trace_id(trace_id: str) -> None:
    """Set the current trace ID.

    Args:
        trace_id: The trace ID to set.
    """
    _trace_id.set(trace_id)


def get_current_span() -> Optional[Dict[str, Any]]:
    """Get the current span context.

    Returns:
        The current span context or None if not set.
    """
    return _current_span.get()


def set_current_span(span: Optional[Dict[str, Any]]) -> None:
    """Set the current span context.

    Args:
        span: The span context to set.
    """
    _current_span.set(span)


def get_baggage_item(key: str) -> Optional[str]:
    """Get a baggage item by key.

    Args:
        key: The baggage item key.

    Returns:
        The baggage item value or None if not found.
    """
    return _baggage.get().get(key)


def set_baggage_item(key: str, value: str) -> None:
    """Set a baggage item.

    Args:
        key: The baggage item key.
        value: The baggage item value.
    """
    baggage = _baggage.get()
    baggage[key] = value
    _baggage.set(baggage)


def get_all_baggage_items() -> Dict[str, str]:
    """Get all baggage items.

    Returns:
        A dictionary of all baggage items.
    """
    return _baggage.get().copy()


def clear_baggage() -> None:
    """Clear all baggage items."""
    _baggage.set({})


def copy_context() -> Dict[str, Any]:
    """Copy the current tracing context.

    Returns:
        A dictionary containing the current context.
    """
    return {
        "trace_id": get_trace_id(),
        "current_span": get_current_span(),
        "baggage": get_all_baggage_items(),
    }


def restore_context(context: Dict[str, Any]) -> None:
    """Restore a tracing context.

    Args:
        context: The context dictionary to restore.
    """
    if "trace_id" in context:
        set_trace_id(context["trace_id"])

    if "current_span" in context:
        set_current_span(context["current_span"])

    if "baggage" in context:
        for key, value in context["baggage"].items():
            set_baggage_item(key, value)
