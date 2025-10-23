"""Span and related data structures."""
import time
import uuid
from typing import Any, Dict, Optional


class Span:
    """Represents a single operation (a span in a trace)."""

    def __init__(
        self,
        name: str,
        trace_id: Optional[str] = None,
        parent_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.name = name
        self.trace_id = trace_id or str(uuid.uuid4())
        self.span_id = str(uuid.uuid4())
        self.parent_id = parent_id
        self.start_time = time.time()
        self.end_time: Optional[float] = None
        self.duration: Optional[float] = None
        self.status = "ok"
        self.tags: Dict[str, Any] = {}
        self.logs: list[Dict[str, Any]] = []
        self.context = context or {}

    def set_tag(self, key: str, value: Any) -> None:
        """Set a tag on the span."""
        self.tags[key] = value

    def log_event(self, level: str, message: str, **kwargs: Any) -> None:
        """Log an event associated with this span."""
        self.logs.append(
            {
                "timestamp": time.time(),
                "level": level,
                "message": message,
                "attributes": kwargs,
            }
        )

    def finish(self, status: str = "ok") -> None:
        """Mark the span as finished."""
        self.end_time = time.time()
        self.duration = (self.end_time - self.start_time) * 1000
        self.status = status

    def to_dict(self) -> Dict[str, Any]:
        """Return a dictionary representation of the span."""
        return {
            "name": self.name,
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_id": self.parent_id,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration": self.duration,
            "status": self.status,
            "tags": self.tags,
            "logs": self.logs,
            "context": self.context,
        }

    def __enter__(self) -> "Span":
        """Allow using a span as a context manager."""
        return self

    def __exit__(
        self, exc_type: Any, exc_val: Any, exc_tb: Any
    ) -> None:  # pragma: no cover
        """Finish the span when exiting the context manager."""
        if exc_val:
            self.set_tag("error", True)
            self.log_event("error", str(exc_val))
            self.finish("error")
        else:
            self.finish()
