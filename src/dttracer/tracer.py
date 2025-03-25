import time
import uuid
import contextlib
from typing import Optional, Dict, Any

from dttracer import context
from dttracer.logger import get_logger
from dttracer.span import Span
from dttracer.transport import get_transport
from dttracer.exporters.base import Exporter

logger = get_logger(__name__)

class Tracer:
    def __init__(self, service_name: str, exporter: Optional[Exporter] = None):
        self.service_name = service_name
        self.exporter = exporter
        self._transport = get_transport()
        logger.info(f"Tracer initialized for service: {self.service_name}")

    def start_span(
        self,
        operation_name: str,
        parent_id: Optional[str] = None,
        tags: Optional[Dict[str, Any]] = None,
        start_time: Optional[float] = None,
    ) -> Span:
        trace_id = context.get_trace_id() or str(uuid.uuid4())
        span_id = str(uuid.uuid4())
        parent_id = parent_id or context.get_span_id()

        if start_time is None:
            start_time = time.time()

        span = Span(
            trace_id=trace_id,
            span_id=span_id,
            parent_id=parent_id,
            operation_name=operation_name,
            start_time=start_time,
            tags=tags or {},
            service_name=self.service_name,
        )
        context.set_span(trace_id, span_id)
        logger.debug(f"Started new span: {span_id} (trace: {trace_id})")

        return span

    def finish_span(self, span: Span, end_time: Optional[float] = None) -> None:
        if end_time is None:
            end_time = time.time()
        span.finish(end_time)
        logger.debug(f"Finished span: {span.span_id}")
        if self.exporter:
            self.exporter.export(span)
        # If no exporter, use the default transport
        self._transport.send(span.to_dict())

    @contextlib.contextmanager
    def start_as_current_span(self, operation_name: str, tags: Optional[Dict[str, Any]] = None):
        span = self.start_span(operation_name=operation_name, tags=tags)
        try:
            with context.use_span(span):
                yield span
        except Exception as e:
            span.set_tag("error", True)
            span.set_tag("error.message", str(e))
            span.log({"event": "error", "error.object": e, "message": str(e)})
            raise
        finally:
            self.finish_span(span)

# A global tracer instance for convenience
_tracer_instance: Optional[Tracer] = None

def get_tracer() -> Tracer:
    global _tracer_instance
    if _tracer_instance is None:
        raise ValueError("Tracer is not initialized. Call dttracer.init() first.")
    return _tracer_instance

def init_tracer(service_name: str, exporter: Optional[Exporter] = None) -> Tracer:
    global _tracer_instance
    _tracer_instance = Tracer(service_name=service_name, exporter=exporter)
    return _tracer_instance

def trace(operation_name: str, tags: Optional[Dict[str, Any]] = None):
    tracer = get_tracer()
    return tracer.start_as_current_span(operation_name, tags)
