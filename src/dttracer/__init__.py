"""distributed-task-tracer (dttracer): A toolkit for distributed tracing.

A lightweight Python library and CLI proxy for instrumenting, tracing,
and debugging complex command-line task pipelines.
"""

from .tracer import Span, generate_span_id

__version__ = "0.1.0"
__all__ = ["Span", "generate_span_id"]
