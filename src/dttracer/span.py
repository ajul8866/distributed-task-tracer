"""
Definition of a Span, the core unit of work in a trace.

A Span represents an operation or a unit of work within a larger trace.
It contains metadata about the operation, such as its name, start time,
duration, and potentially logs and tags.
"""

import time
import uuid
from typing import Dict, Any, Optional


class Span:
    """A single operation within a trace."""

    def __init__(self,
                 operation_name: str,
                 trace_id: str,
                 parent_id: Optional[str] = None,
                 start_time: Optional[float] = None):
        self.span_id = str(uuid.uuid4())
        self.trace_id = trace_id
        self.parent_id = parent_id
        self.operation_name = operation_name
        self.start_time = start_time or time.time()
        self.end_time: Optional[float] = None
        self.tags: Dict[str, Any] = {}
        self.logs: list[Dict[str, Any]] = []

    def set_tag(self, key: str, value: Any):
        """Sets a tag on the span."""
        self.tags[key] = value

    def log_event(self, payload: Dict[str, Any]):
        """Adds a log event to the span."""
        self.logs.append({
            'timestamp': time.time(),
            'payload': payload
        })

    def finish(self, end_time: Optional[float] = None):
        """Marks the span as finished."""
        if self.end_time is not None:
            # Span already finished
            return
        self.end_time = end_time or time.time()

    def duration(self) -> Optional[float]:
        """Calculates the duration of the span."""
        if self.end_time is None:
            return None
        return self.end_time - self.start_time

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the span to a dictionary."""
        return {
            'span_id': self.span_id,
            'trace_id': self.trace_id,
            'parent_id': self.parent_id,
            'operation_name': self.operation_name,
            'start_time': self.start_time,
            'end_time': self.end_time,
            'duration': self.duration(),
            'tags': self.tags,
            'logs': self.logs,
        }
