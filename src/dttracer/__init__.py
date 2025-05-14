"""A distributed tracing and debugging toolkit for CLI-based tasks."""

from .tracer import Tracer, trace
from .span import Span, SpanKind, SpanStatus
from .context import Context, ContextCarrier, get_current_span, set_current_span
from .transport import Transport
from .logger import logger

__version__ = "0.1.0"
__all__ = [
    "Tracer",
    "trace",
    "Span",
    "SpanKind",
    "SpanStatus",
    "Context",
    "ContextCarrier",
    "get_current_span",
    "set_current_span",
    "Transport",
    "logger",
]
