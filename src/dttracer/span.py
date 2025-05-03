"""Core Span implementation for dttracer.

A Span represents a single operation within a trace. It has a start time,
an end time, a name, and other metadata.
"""

import time
import uuid
from typing import Any, Dict, Optional

from .logger import get_logger

logger = get_logger()


class Span:
    """Represents a single operation in a trace."""

    def __init__(self, name: str, trace_id: Optional[str] = None, parent_id: Optional[str] = None):
        """Initializes a new Span.

        Args:
            name: The name of the operation (e.g., 'script.run', 'db.query').
            trace_id: The ID of the trace this span belongs to. If None, a new
                      one is generated.
            parent_id: The ID of the parent span. If None, this is a root span.
        """
        self.name = name
        self.trace_id = trace_id or str(uuid.uuid4())
        self.span_id = str(uuid.uuid4())
        self.parent_id = parent_id
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self._metadata: Dict[str, Any] = {}
        self.status = "ok"
        self.error_message: Optional[str] = None

    def start(self) -> None:
        """Marks the start of the span."""
        if self.start_time is not None:
            logger.warning("Attempting to start an already started span '%s'", self.name)
            return

        self.start_time = time.monotonic()
        logger.debug("Span '%s' started (ID: %s)", self.name, self.span_id)

    def end(self) -> None:
        """Marks the end of the span."""
        if self.end_time is not None:
            logger.warning("Attempting to end an already ended span '%s'", self.name)
            return
        if self.start_time is None:
            logger.warning("Attempting to end a span '%s' that has not started", self.name)
            return

        self.end_time = time.monotonic()
        logger.debug("Span '%s' ended (ID: %s)", self.name, self.span_id)

    def set_status(self, status: str, error_message: Optional[str] = None) -> None:
        """Sets the status of the span.

        Args:
            status: The status of the operation (e.g., 'ok', 'error').
            error_message: A message describing the error, if any.
        """
        self.status = status
        self.error_message = error_message

    def set_metadata(self, key: str, value: Any) -> None:
        """Sets a metadata key-value pair for the span.

        Args:
            key: The metadata key.
            value: The metadata value.
        """
        # Do not overwrite existing metadata unless explicitly allowed
        if key in self._metadata:
            logger.debug(
                "Metadata key '%s' already exists for span '%s'. Skipping.",
                key,
                self.name,
            )
        else:
            self._metadata[key] = value

    def get_metadata(self) -> Dict[str, Any]:
        """Returns a copy of the span's metadata."""
        return self._metadata.copy()

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the span to a dictionary."""
        duration = None
        if self.start_time is not None and self.end_time is not None:
            duration = self.end_time - self.start_time

        return {
            "name": self.name,
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_id": self.parent_id,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_sec": duration,
            "status": self.status,
            "error_message": self.error_message,
            "metadata": self.get_metadata(),
        }
