"""Module for defining Span, the core unit of work in a trace.

A Span represents a single operation within a larger trace. It contains
information about the operation name, start time, duration, status,
and associated key-value attributes (tags).
"""

import time
import uuid
from contextlib import contextmanager
from typing import Any, Dict, Generator, Optional

from dttracer.logger import get_logger


class Span:
    """Represents a single operation within a distributed trace.

    Attributes:
        operation_name: The name of the operation (e.g., a function name).
        trace_id: The unique identifier for the entire trace.
        span_id: The unique identifier for this specific span.
        parent_id: The span_id of the parent span, if any.
        start_time: The timestamp (in seconds) when the span started.
        end_time: The timestamp (in seconds) when the span ended.
        tags: A dictionary of key-value pairs for metadata.
        status: The status of the span (e.g., 'ok', 'error').
    """

    def __init__(
        self,
        operation_name: str,
        trace_id: Optional[str] = None,
        parent_id: Optional[str] = None,
        tags: Optional[Dict[str, Any]] = None,
    ):
        """Initializes a new Span."""
        self.operation_name = operation_name
        self.trace_id = trace_id or str(uuid.uuid4())
        self.span_id = str(uuid.uuid4())
        self.parent_id = parent_id
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.tags = tags or {}
        self.status = "ok"
        self.logger = get_logger(__name__)

    def start(self) -> None:
        """Starts the span by setting its start time to the current time."""
        self.start_time = time.time()

    def finish(self) -> None:
        """Finishes the span by setting its end time to the current time."""
        if self.start_time is None:
            # This case can happen if finish() is called on an un-started span
            # We will log a warning and treat the duration as zero.
            self.logger.warning(
                "Span '%s' finished before it was started.", self.operation_name
            )
            self.start_time = time.time()
        self.end_time = time.time()

    def set_tag(self, key: str, value: Any) -> None:
        """Sets a tag (key-value pair) on the span."""
        self.tags[key] = value

    def set_status(self, status: str) -> None:
        """Sets the status of the span."""
        self.status = status

    def get_duration(self) -> float:
        """Calculates and returns the duration of the span in milliseconds.

        Returns:
            The duration in milliseconds. Returns 0.0 if the span has not finished.
        """
        if self.start_time is None or self.end_time is None:
            return 0.0
        return (self.end_time - self.start_time) * 1000

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the span to a dictionary."""
        return {
            "operation_name": self.operation_name,
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_id": self.parent_id,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_ms": self.get_duration(),
            "tags": self.tags,
            "status": self.status,
        }

    @contextmanager
    def record(self) -> Generator["Span", None, None]:
        """A context manager to automatically record the start and end of a span.

        Yields:
            The span instance itself.
        """
        self.start()
        try:
            yield self
        except Exception:
            # If an exception occurs within the context, mark the span as 'error'.
            self.set_status("error")
            raise
        finally:
            # Ensure finish() is always called, even if no exception occurred.
            self.finish()
