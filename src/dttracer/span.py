import time
from typing import Optional, Dict, Any, List

class Span:
    def __init__(self, trace_id: str, span_id: str, operation_name: str,
                 start_time: float, parent_id: Optional[str] = None,
                 tags: Optional[Dict[str, Any]] = None,
                 service_name: str = "unknown_service"):
        self.trace_id = trace_id
        self.span_id = span_id
        self.parent_id = parent_id
        self.operation_name = operation_name
        self.start_time = start_time
        self.end_time: Optional[float] = None
        self.duration: Optional[float] = None
        self.tags = tags or {}
        self.service_name = service_name
        self.logs: List[Dict[str, Any]] = []

    def set_tag(self, key: str, value: Any) -> None:
        self.tags[key] = value

    def log(self, payload: Dict[str, Any]) -> None:
        # Using event_time from OpenTelemetry convention
        event_payload = {
            "timestamp": time.time(),
            "attributes": payload,
        }
        self.logs.append(event_payload)

    def finish(self, end_time: Optional[float] = None) -> None:
        if self.end_time is not None:
            # Span already finished
            return
        if end_time is None:
            self.end_time = time.time()
        else:
            self.end_time = end_time
        self.duration = self.end_time - self.start_time

    def to_dict(self) -> Dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_id,
            "operation_name": self.operation_name,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration": self.duration,
            "tags": self.tags,
            "service_name": self.service_name,
            "logs": self.logs,
        }
