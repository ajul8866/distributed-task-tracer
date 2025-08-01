"""A distributed tracing and debugging toolkit for CLI-based task pipelines."""

from .tracer import Tracer
from .span import Span, SpanKind
from .context import Context, set_current, get_current_for_instrumentation, clear

__version__ = "0.1.0"
__all__ = [
    "Tracer",
    "Span",
    "SpanKind",
    "Context",
    "set_current",
    "get_current_for_instrumentation",
    "clear",
]
