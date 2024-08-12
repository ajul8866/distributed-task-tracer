"""distributed-task-tracer: A toolkit for tracing CLI task pipelines.

This library provides the core instrumentation capabilities for tracing
execution flows across multiple processes and machines.

Example Usage:
    from dttracer import Tracer

    # Initialize the tracer for your service/application.
    tracer = Tracer("my-awesome-cli-tool")

    # Use the context manager for simple, automatic span management.
    with tracer.start_as_current_span("process-data") as span:
        span.set_tag("user.id", 123)
        # ... your application logic here ...

    # For more complex or manual control:
    # span = tracer.start_span("manual-operation")
    # try:
    #     # ... do work ...
    #     tracer.finish_span(span)
    # except Exception as e:
    #     tracer.finish_span(span, status=SpanStatus.ERROR)
    #     raise
"""

from .span import Span, SpanStatus
from .tracer import Tracer

__all__ = [
    "Tracer",
    "Span",
    "SpanStatus",
]
