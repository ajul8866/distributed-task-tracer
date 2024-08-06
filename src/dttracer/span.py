"""Core span implementation for dttracer.

This module provides the `TraceSpan` class, which represents a single
unit of work in a distributed trace. Spans can be nested to represent a
hierarchy of operations and contain timing information, logs, and status.
"""

import time
import uuid
from typing import Any, Dict, List, Optional


class TraceSpan:
    """A trace span representing a specific operation or task.

    A `TraceSpan` records the start and end time of an operation,
    its name, and a unique ID. It can also contain logs and a status
    (e.g., 'ok' or 'error'). Spans can have a parent, creating a
    hierarchical tree of operations.
    """

    def __init__(
        self,
        operation_name: str,
        trace_id: Optional[str] = None,
        parent_id: Optional[str] = None,
        start_time: Optional[float] = None,
    ):
        """Initialize a new TraceSpan.

        Args:
            operation_name: The name of the operation being traced.
            trace_id: The unique identifier for the entire trace.
                         A new UUID4 is generated if not provided.
            parent_id: The ID of the parent span, if any.
            start_time: The timestamp when the span started.
                        Defaults to the current time.
        """
        self.operation_name: str = operation_name
        self.span_id: str = str(uuid.uuid4())
        self.trace_id: str = trace_id or self.span_id
        self.parent_id: Optional[str] = parent_id

        self.start_time: float = start_time or time.time()
        self.end_time: Optional[float] = None
        self.duration_ms: Optional[float] = None

        self.status: str = "ok"
        self.logs: List[Dict[str, Any]] = []
        self.tags: Dict[str, Any] = {}

    def set_tag(self, key: str, value: Any) -> None:
        """Set a key-value tag on the span.

        Tags can be used to add metadata to a span, such as component
        names or environment variables.
        """
        self.tags[key] = value

    def log(self, message: str, level: str = "info", payload: Optional[Dict[str, Any]] = None) -> None:
        """Add a log entry to the span.

        Args:
            message: The log message.
            level: The log level (e.g., 'info', 'debug', 'warn', 'error').
            payload: Optional structured data to include with the log.
        """
        log_entry = {
            "timestamp": time.time(),
            "level": level,
            "message": message,
            "payload": payload or {},
        }
        self.logs.append(log_entry)

    def finish(self, end_time: Optional[float] = None) -> None:
        """Mark the span as finished.

        This records the end time and calculates the duration of the span.
        This method should be called when the operation the span represents
        is complete.
        """
        self.end_time = end_time or time.time()
        if self.end_time < self.start_time:
            raise ValueError("End time cannot be before start time.")
        self.duration_ms = (self.end_time - self.start_time) * 1000

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the span to a dictionary.

        Returns:
            A dictionary representation of the span's data.
        """
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_id": self.parent_id,
            "operation_name": self.operation_name,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_ms": self.duration_ms,
            "status": self.status,
            "tags": self.tags,
            "logs": self.logs,
        }
