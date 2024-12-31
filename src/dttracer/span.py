"""Core span abstraction for dttracer."""
import time
import uuid
from typing import Dict, Optional

from .context import context, SpanContext


class Span:
    """Represents a single operation within a trace."""

    def __init__(
        self,
        operation_name: str,
        parent: Optional["Span"] = None,
        context: Optional[SpanContext] = None,
    ) -> None:
        self.operation_name = operation_name
        self.span_id: str = str(uuid.uuid4())
        self.trace_id: str
        self.parent_span_id: Optional[str] = None

        if context:
            self.context = context
            self.trace_id = context.trace_id
        elif parent:
            self.context = parent.context
            self.trace_id = parent.trace_id
            self.parent_span_id = parent.span_id
        else:
            self.trace_id = str(uuid.uuid4())
            self.context = SpanContext(trace_id=self.trace_id, span_id=self.span_id)

        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.tags: Dict[str, any] = {}
        self.logs: list[Dict[str, any]] = []

    def start(self) -> None:
        """Record the start time of the span."""
        self.start_time = time.time()

    def finish(self) -> None:
        """Record the end time of the span."""
        if self.start_time is None:
            raise RuntimeError("Span has not been started.")
        self.end_time = time.time()

    def set_tag(self, key: str, value: any) -> None:
        """Set a tag on the span."""
        self.tags[key] = value

    def log_event(self, event: Dict[str, any]) -> None:
        """Log an event associated with this span."""
        if 'timestamp' not in event:
            event['timestamp'] = time.time()
        self.logs.append(event)

    def to_dict(self) -> Dict[str, any]:
        """Convert the span to a dictionary for serialization."""
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "operation_name": self.operation_name,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "tags": self.tags,
            "logs": self.logs,
        }

    def __enter__(self):
        self.start()
        context.set_current_span(self)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.set_tag("error", True)
            self.log_event({"event": "error", "error.object": exc_val, "message": str(exc_val)})
        self.finish()
        context.clear_current_span()

