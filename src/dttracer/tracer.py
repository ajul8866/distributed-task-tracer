"""Core tracing logic."""

import threading
import time
import uuid
from typing import List, Optional, Dict

from .span import Span
from .context import Context, current_context
from .exporters import get_exporter, list_exporters, register_exporter
from .settings import get_settings


class Tracer:
    """The central tracer for creating and managing spans."""

    def __init__(self):
        self._active_spans: List[Span] = []
        self._lock = threading.Lock()
        self._exporters = {}
        self._initialize_exporters()

    def _initialize_exporters(self):
        """Initializes and configures exporters based on settings."""
        settings = get_settings()
        exporter_configs = settings.get('exporters', {})

        # Ensure a default exporter is configured if none are specified
        if not exporter_configs:
            exporter_configs = {'console': {}}

        for name, config in exporter_configs.items():
            try:
                exporter_class = get_exporter(name)
                self._exporters[name] = exporter_class(options=config)
            except KeyError:
                print(f"Warning: Exporter '{name}' is not available. Skipping.")
                print(f"Available exporters: {', '.join(list_exporters())}")

    def start_span(
        self,
        operation_name: str,
        parent_context: Optional[Context] = None,
        tags: Optional[Dict[str, Any]] = None,
    ) -> Span:
        """Starts a new span."""
        trace_id = str(uuid.uuid4())
        parent_span_id = parent_context.span_id if parent_context else None

        span = Span(
            operation_name=operation_name,
            trace_id=trace_id,
            parent_span_id=parent_span_id,
            tags=tags or {},
        )

        with self._lock:
            self._active_spans.append(span)

        # Propagate context
        current_context.set(span.context)

        return span

    def end_span(self, span: Span):
        """Finishes a span and exports it."""
        if span.end_time:
            return  # Span already ended

        span.end()
        with self._lock:
            if span in self._active_spans:
                self._active_spans.remove(span)

        # Export the span using all configured exporters
        for exporter in self._exporters.values():
            try:
                exporter.export([span])
            except Exception as e:
                print(f"Error exporting span with {exporter.get_name()}: {e}")

    def get_active_spans(self) -> List[Span]:
        """Returns a copy of the list of currently active spans."""
        with self._lock:
            return self._active_spans.copy()


# A singleton instance for easy access
_tracer_instance = None
_tracer_lock = threading.Lock()


def get_tracer() -> Tracer:
    """Returns the singleton tracer instance."""
    global _tracer_instance
    if _tracer_instance is None:
        with _tracer_lock:
            if _tracer_instance is None:
                _tracer_instance = Tracer()
    return _tracer_instance
