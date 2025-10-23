"""Core tracing logic."""
import os
import atexit
import uuid
from typing import Any, Dict, Optional, List, Callable

from .span import Span
from .exporters.base import Exporter
from .exporters.console import ConsoleExporter
from .settings import SETTINGS


class Tracer:
    """Manages the creation and lifecycle of spans."""

    def __init__(self, service_name: str) -> None:
        self.service_name = service_name
        self.active_spans: Dict[str, Span] = {}
        self.exporters: List[Exporter] = []
        self._is_active = True

        # Default to console exporter if no exporters are configured
        if not self.exporters:
            if SETTINGS["CONSOLE_ENABLED"]:
                self.add_exporter(ConsoleExporter())
            # Future exporters like APIExporter will be added here

        atexit.register(self.shutdown)

    def add_exporter(self, exporter: Exporter) -> None:
        """Add an exporter to the tracer."""
        self.exporters.append(exporter)

    def start_span(
        self,
        name: str,
        parent: Optional[Span] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> Span:
        """Start a new span."""
        trace_id = None
        parent_id = None

        if parent:
            trace_id = parent.trace_id
            parent_id = parent.span_id
        else:
            # This is a root span
            trace_id = str(uuid.uuid4())

        span = Span(name=name, trace_id=trace_id, parent_id=parent_id, context=context)
        self.active_spans[span.span_id] = span
        return span

    def finish_span(self, span: Span, status: str = "ok") -> None:
        """Finish a span and export it."""
        span.finish(status)
        if span.span_id in self.active_spans:
            del self.active_spans[span.span_id]

        if self._is_active:
            for exporter in self.exporters:
                exporter.export(span)

    def shutdown(self) -> None:
        """Shutdown the tracer and flush all remaining spans."""
        self._is_active = False
        # Export any active spans before shutting down
        for span in list(self.active_spans.values()):
            self.finish_span(span, "shutdown")

        for exporter in self.exporters:
            try:
                exporter.shutdown()
            except Exception as e:
                print(f"Error shutting down exporter: {e}")


# Global tracer instance
_global_tracer: Optional[Tracer] = None


def init_tracer(service_name: str) -> Tracer:
    """Initialize the global tracer instance."""
    global _global_tracer  # noqa: PLW0603
    _global_tracer = Tracer(service_name=service_name)
    return _global_tracer


def get_tracer() -> Optional[Tracer]:
    """Get the current global tracer instance."""
    return _global_tracer


class DummySpan:
    """A dummy span that does nothing. Used when tracer is not initialized."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.trace_id = ""
        self.span_id = ""
        self.parent_id = None
        self.start_time = 0
        self.end_time: Optional[float] = None
        self.duration: Optional[float] = None
        self.status = "ok"
        self.tags: Dict[str, Any] = {}
        self.logs: list[Dict[str, Any]] = []
        self.context = {}

    def set_tag(self, key: str, value: Any) -> None:
        """Set a tag (no-op)."""
        pass

    def log_event(self, level: str, message: str, **kwargs: Any) -> None:
        """Log an event (no-op)."""
        pass

    def finish(self, status: str = "ok") -> None:
        """Finish the span (no-op)."""
        pass

    def __enter__(self) -> "DummySpan":
        """Return self for context manager use."""
        return self

    def __exit__(
        self, exc_type: Any, exc_val: Any, exc_tb: Any
    ) -> None:  # pragma: no cover
        """Exit context manager (no-op)."""
        pass


def trace(name: Optional[str] = None) -> Callable:
    """Decorator to trace a function."""

    def decorator(func: Callable) -> Callable:
        func_name = name or f"{func.__module__}.{func.__qualname__}"

        def wrapper(*args: Any, **kwargs: Any) -> Any:
            tracer = get_tracer()
            if not tracer:
                # If tracer is not initialized, just execute the function
                return func(*args, **kwargs)

            with tracer.start_span(func_name) as span:
                # Add function arguments as tags
                if SETTINGS["INCLUDE_ARGS"]:
                    for i, arg in enumerate(args):
                        span.set_tag(f"arg.{i}", str(arg))
                    for key, value in kwargs.items():
                        span.set_tag(f"arg.{key}", str(value))

                try:
                    result = func(*args, **kwargs)
                    return result
                except Exception as e:
                    span.set_tag("error", True)
                    span.log_event("error", str(e))
                    span.finish("error")
                    raise

        return wrapper

    return decorator
