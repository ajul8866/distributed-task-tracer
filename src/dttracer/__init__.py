"""
distributed-task-tracer (dttracer)

A lightweight library for instrumenting and tracing distributed task pipelines.
"""

from .tracer import DTracer, trace, finish_trace

__version__ = "0.1.0"
__all__ = ["DTracer", "trace", "finish_trace"]
