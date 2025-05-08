import time
from typing import Optional, Dict, Any
from enum import Enum
from .context import Context


class SpanKind(Enum):
    INTERNAL = 0
    SERVER = 1
    CLIENT = 2
    PRODUCER = 3
    CONSUMER = 4


class Span:
    def __init__(
        self,
        trace_id: str,
        span_id: str,
        name: str,
        kind: SpanKind,
        start_time: float,
        parent_context: Optional[Context] = None,
    ):
        self.trace_id = trace_id
        self.span_id = span_id
        self.parent_span_id = parent_context.span_id if parent_context else None
        self.name = name
        self.kind = kind
        self.start_time = start_time
        self.end_time: Optional[float] = None
        self.attributes: Dict[str, Any] = {}
        self.events: List[Dict[str, Any]] = []
        self.status: Optional[Dict[str, Any]] = None
        self._is_recording: bool = True

    def set_attributes(self, attributes: Dict[str, Any]) -> None:
        if not self.is_recording():
            return
        self.attributes.update(attributes)

    def add_event(self, name: str, attributes: Optional[Dict[str, Any]] = None) -> None:
        if not self.is_recording():
            return
        event = {"name": name, "timestamp": time.time(), "attributes": attributes or {}}
        self.events.append(event)

    def set_status(self, code: int, message: Optional[str] = None) -> None:
        if not self.is_recording():
            return
        self.status = {"code": code, "message": message}

    def end(self) -> None:
        if not self.is_recording():
            return
        if self.end_time is None:
            self.end_time = time.time()

    def get_context(self) -> Context:
        return Context(trace_id=self.trace_id, span_id=self.span_id, is_sampled=self.is_recording())

    def to_dict(self) -> Dict[str, Any]:
        # Non-sampled spans are not serialized for transport
        if not self.is_recording():
            raise ValueError("Cannot serialize a non-recording span.")

        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "name": self.name,
            "kind": self.kind.name,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "attributes": self.attributes,
            "events": self.events,
            "status": self.status,
        }
    
    def set_recording(self, is_recording: bool) -> None:
        self._is_recording = is_recording

    def is_recording(self) -> bool:
        return self._is_recording
