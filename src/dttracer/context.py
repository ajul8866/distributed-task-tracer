"""Context management for distributed tracing.

This module provides thread-local storage for the current active span.
It's a lightweight mechanism for implicitly passing trace context
down a call stack, avoiding the need to manually pass span objects.

This is primarily used by the library's instrumentation, but can also
be used directly in user applications.
"""

import threading
from typing import Optional

from dttracer.span import Span

# A thread-local storage variable to hold the currently active span.
# This ensures that spans are correctly isolated in multi-threaded
# applications.
_thread_local: threading.local = threading.local()


def get_active_span() -> Optional[Span]:
    """Retrieve the currently active span from the local context.

    Returns:
        The active Span if one has been set, otherwise None.
    """
    return getattr(_thread_local, "active_span", None)


def set_active_span(span: Span) -> None:
    """Set the active span in the local context.

    This is called automatically by `Tracer.start_span`.

    Args:
        span: The Span to set as active.
    """
    _thread_local.active_span = span


def clear_active_span() -> None:
    """Clear the currently active span from the local context."""
    if hasattr(_thread_local, "active_span"):
        del _thread_local.active_span


class Context:
    """A context manager for setting the active span for a block of code.

    This is useful for manually instrumenting a function or a code block.
    When the context manager exits, the previous active span is restored.

    Example:
        >>> tracer = get_tracer()
        >>> parent_span = tracer.start_span('parent-operation')
        >>> with Context(parent_span):
        ...     child_span = tracer.start_span('child-operation')
        ...     # ... do work ...
        ...     child_span.finish()
        >>> parent_span.finish()
    """

    def __init__(self, span: Span):
        """Initialize the context manager.

        Args:
            span: The span to be set as active within the context.
        """
        self.span = span
        self.previous_span: Optional[Span] = None

    def __enter__(self) -> "Context":
        """Enter the context, setting the active span.

        Returns:
            The context manager instance.
        """
        self.previous_span = get_active_span()
        set_active_span(self.span)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit the context, restoring the previous active span.

        Args:
            exc_type: The type of the exception that caused the context to be exited.
            exc_val: The exception instance.
            exc_tb: The exception traceback.
        """
        if self.previous_span:
            set_active_span(self.previous_span)
        else:
            clear_active_span()
