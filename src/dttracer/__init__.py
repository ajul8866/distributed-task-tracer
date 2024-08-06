"""distributed-task-tracer: A distributed tracing toolkit.

A lightweight library and CLI tool for tracing and debugging
complex, distributed command-line workflows.
"""

from .span import TraceSpan

__version__ = "0.1.0"
__all__ = [
    "TraceSpan",
]
