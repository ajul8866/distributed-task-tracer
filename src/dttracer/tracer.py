"""Core tracing functionality for dttracer."""

import os
import time
import uuid
from typing import Optional, Dict, Any

from .context import SpanContext, get_current_context
from .settings import get_settings


class Span:
    """Represents a single operation within a trace."""

    def __init__(self, name: str, context: Optional[SpanContext] = None):
        self.name = name
        self.context = context or SpanContext()
        self.start_time = time.time()
        self.end_time: Optional[float] = None
        self.tags: Dict[str, Any] = {}
        self.logs: list = []

    def set_tag(self, key: str, value: Any) -> 'Span':
        """Adds a tag to the span."""
        self.tags[key] = value
        return self

    def log(self, message: str, level: str = 'info') -> 'Span':
        """Adds a log message to the span."""
        self.logs.append({'message': message, 'level': level, 'timestamp': time.time()})
        return self

    def finish(self) -> None:
        """Marks the span as finished and sends it to the collector."""
        if self.end_time is None:
            self.end_time = time.time()

        settings = get_settings()
        if settings.collector_endpoint:
            self._send_span()

    def _send_span(self) -> None:
        """Placeholder for sending the span data to a collector."""
        # In a full implementation, this would serialize and send the span
        # to the configured collector endpoint (e.g., via HTTP or gRPC).
        print(f"[dttracer] Span to be sent: {self.to_dict()}")

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the span to a dictionary."""
        return {
            'trace_id': self.context.trace_id,
            'parent_span_id': self.context.span_id, # This is the span_id of the parent
            'span_id': self.context.span_id,
            'name': self.name,
            'start_time': self.start_time,
            'end_time': self.end_time,
            'duration': (self.end_time - self.start_time) if self.end_time else None,
            'tags': self.tags,
            'logs': self.logs,
            'hostname': os.uname().nodename,
        }

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.set_tag('error', True)
            self.log(f'Exception: {exc_val}', level='error')
        self.finish()


def start_span(name: str) -> Span:
    """Starts a new span, inheriting context if available."""
    parent_context = get_current_context()
    if parent_context:
        new_context = SpanContext(trace_id=parent_context.trace_id)
    else:
        new_context = SpanContext()
    return Span(name, context=new_context)
