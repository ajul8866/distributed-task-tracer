"""Defines the Span class for tracing individual operations."""
import time
import uuid
from typing import Optional, Dict, Any, List
from . import settings


class Span:
    """Represents a single operation in a trace.

    Spans are the core building block of a trace. They record
    the start time, duration, and other metadata about an operation.
    """

    def __init__(
        self,
        operation_name: str,
        trace_id: Optional[str] = None,
        parent_span_id: Optional[str] = None,
        tags: Optional[Dict[str, Any]] = None,
    ):
        self.trace_id = trace_id or str(uuid.uuid4())
        self.span_id = str(uuid.uuid4())
        self.parent_span_id = parent_span_id
        self.operation_name = operation_name
        self.start_time = time.time()
        self.end_time: Optional[float] = None
        self.tags = tags or {}
        self.logs: List[Dict[str, Any]] = []

    def set_tag(self, key: str, value: Any):
        """Adds a tag to the span."""
        self.tags[key] = value

    def log_event(self, message: str, payload: Optional[Dict[str, Any]] = None):
        """Logs an event with an optional payload."""
        self.logs.append({"message": message, "payload": payload})

    def finish(self):
        """Marks the end of the operation."""
        if self.end_time is None:
            self.end_time = time.time()

    def duration_ms(self) -> float:
        """Returns the duration of the span in milliseconds.

        Returns:
            The duration in milliseconds, or 0 if the span is not finished.
        """
        if self.end_time is None:
            # Span is not finished, duration is from start to now.
            return (time.time() - self.start_time) * 1000
        return (self.end_time - self.start_time) * 1000

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the span to a dictionary for transport."""
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "operation_name": self.operation_name,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_ms": self.duration_ms(),
            "tags": self.tags,
            "logs": self.logs,
        }
