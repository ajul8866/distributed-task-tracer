"""Defines the Span and SpanEvent data structures.

A Span represents a single operation within a trace. It contains a name,
time information, and other metadata. Spans can be nested to form a
call hierarchy.

A SpanEvent is a point-in-time event that occurs within a span's duration,
such as a log message or an exception.
"""

import time
from typing import Any, Dict, List, Optional


class SpanEvent:
    """Represents an event that occurred on a span."""

    def __init__(
        self,
        name: str,
        timestamp: Optional[float] = None,
        attributes: Optional[Dict[str, Any]] = None,
    ):
        """Initializes a SpanEvent.

        Args:
            name: The name of the event.
            timestamp: The timestamp of the event in seconds since the epoch.
                If None, the current time is used.
            attributes: A dictionary of attributes for the event.
        """
        self.name = name
        self.timestamp = timestamp or time.time()
        self.attributes = attributes or {}


class Span:
    """Represents a single operation in a distributed trace.

    It records the start and end time of the operation, along with
    metadata such as tags and logs.
    """

    def __init__(
        self,
        operation_name: str,
        context: Any,  # Placeholder for context object
        parent: Optional["Span"] = None,
    ):
        """Initializes a Span.

        Args:
            operation_name: The name of the operation being traced.
            context: The tracing context.
            parent: The parent span, if this is a child span.
        """
        self.operation_name = operation_name
        self.context = context
        self.parent = parent
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.tags: Dict[str, Any] = {}
        self.logs: List[SpanEvent] = []
        self._status: str = "ok"

    def start(self) -> None:
        """Starts the span, recording the start time."""
        self.start_time = time.time()

    def finish(self) -> None:
        """Finishes the span, recording the end time."""
        self.end_time = time.time()

    def set_tag(self, key: str, value: Any) -> None:
        """Sets a tag on the span.

        Args:
            key: The tag key.
            value: The tag value.
        """
        self.tags[key] = value

    def log_event(self, name: str, attributes: Optional[Dict[str, Any]] = None) -> None:
        """Records an event that occurred within the span.

        Args:
            name: The name of the event.
            attributes: A dictionary of attributes for the event.
        """
        self.logs.append(SpanEvent(name, attributes=attributes))

    def set_error(self, message: str) -> None:
        """Marks the span as having an error.

        Args:
            message: The error message.
        """
        self._status = "error"
        self.set_tag("error", True)
        self.set_tag("error.message", message)
        self.log_event("error", {"message": message})

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the span to a dictionary."""
        return {
            "operation_name": self.operation_name,
            "trace_id": self.context.trace_id,
            "span_id": self.context.span_id,
            "parent_span_id": self.parent.context.span_id if self.parent else None,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration": (self.end_time or 0) - (self.start_time or 0),
            "tags": self.tags,
            "logs": [log.__dict__ for log in self.logs],
            "status": self._status,
        }
