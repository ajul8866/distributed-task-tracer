"""Core tracing functionality for dttracer.

Provides the `Span` class for generating trace data and the
`generate_span_id` utility function.
"""

import time
import uuid

from typing import Optional, Dict, Any


def generate_span_id() -> str:
    """Generates a new, random 64-bit span ID.

    Returns:
        A unique string identifier for a span.
    """
    return uuid.uuid4().hex[:16]


class Span:
    """A single unit of work in a trace.

    A span represents a timed operation. It contains a name, a unique
    ID, a reference to its parent span, and a dictionary of metadata.
    """

    def __init__(self, name: str, parent_span: Optional['Span'] = None):
        """Initializes a new Span.

        Args:
            name: A descriptive name for the operation.
            parent_span: The parent Span, if this is a child operation.
        """
        self.name = name
        self.id = generate_span_id()
        self.parent_id: Optional[str] = parent_span.id if parent_span else None
        self.start_time = time.time()
        self.end_time: Optional[float] = None
        self.metadata: Dict[str, Any] = {}
        self.logs: list[Dict[str, Any]] = []

    def set_metadata(self, key: str, value: Any) -> None:
        """Sets a metadata key-value pair on the span."""
        self.metadata[key] = value

    def log_event(self, message: str, **kwargs) -> None:
        """Logs an event with an optional timestamp and fields.

        Args:
            message: The log message.
            **kwargs: Additional fields to include with the log event.
        """
        self.logs.append({
            'timestamp': time.time(),
            'message': message,
            'fields': kwargs
        })

    def finish(self) -> None:
        """Marks the span as finished and records the end time."""
        if self.end_time is None:
            self.end_time = time.time()

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the span into a dictionary.

        Returns:
            A dictionary representation of the span's data.
        """
        return {
            'name': self.name,
            'id': self.id,
            'parent_id': self.parent_id,
            'start_time': self.start_time,
            'end_time': self.end_time,
            'metadata': self.metadata,
            'logs': self.logs,
        }
