import os
import sys
import uuid
import atexit

from .span import Span, SpanKind
from .context import Context, get_current_context, set_current_context
from .exporters import get_exporter_classes, get_enabled_exporters
from .collector import SpanCollector, Collector, CollectorSingleton
from .settings import settings
from .logger import get_logger

logger = get_logger(__name__)

class DtTracer:
    """
    The main tracer class responsible for creating spans,
    managing context, and coordinating data collection and exporting.
    """
    def __init__(self):
        # Initialize the core components
        self.span_collector = SpanCollector(max_spans=settings.MAX_SPANS)
        enabled_exporters = get_enabled_exporters()
        self.collector = Collector(self.span_collector, enabled_exporters)
        CollectorSingleton.initialize(self.collector)

        # Ensure a clean shutdown
        atexit.register(self.shutdown)

    def start_span(self, name: str, kind: SpanKind = SpanKind.INTERNAL, parent_context: Context | None = None) -> Span:
        """
        Starts a new span.

        If a parent_context is provided, the new span will be linked to it.
        Otherwise, it will be linked to the currently active context.
        If there is no active context, a new root trace is created.
        """
        parent_ctx = parent_context or get_current_context()

        if parent_ctx:
            trace_id = parent_ctx.trace_id
            parent_span_id = parent_ctx.span_id
        else:
            trace_id = str(uuid.uuid4())
            parent_span_id = None

        context = Context(trace_id=trace_id, span_id=str(uuid.uuid4()))

        span = Span(
            name=name,
            context=context,
            parent_span_id=parent_span_id,
            kind=kind,
            tags={"service.name": settings.SERVICE_NAME},
        )
        
        # Set the new span as the active context
        set_current_context(context)
        
        logger.debug(f"Starting span: {name} (trace_id: {trace_id}, span_id: {context.span_id})")

        return span

    def shutdown(self):
        """
        Flushes all pending spans and shuts down the collector and exporters.
        This method is automatically called on program exit via atexit.
        """
        logger.info("Shutting down dttracer...")
        CollectorSingleton.shutdown_instance()
        logger.info("dttracer shutdown complete.")


def start_as_subprocess(command: list[str], name: str | None = None) -> None:
    """
    Utility function to run a command as a subprocess with tracing context.
    It injects the current trace context into the subprocess's environment.
    """
    ctx = get_current_context()
    env = os.environ.copy()
    if ctx:
        env["DT_TRACE_ID"] = ctx.trace_id
        env["DT_PARENT_SPAN_ID"] = ctx.span_id
        
    if name:
        # Use the name for the span, and pass it to the subprocess
        span = tracer.start_span(name=name, kind=SpanKind.PROCESS)
        span.set_tag("os.command", " ".join(command))
        # In a real scenario, you'd use subprocess.Popen and wait for it to finish
        # to properly close the span. For now, this is a placeholder.
        span.finish()

    # This would normally be subprocess.run or Popen
    print(f"[DT-Trace-Proxy] Would execute: {' '.join(command)} with context {ctx}")
    # Example: subprocess.run(command, env=env)


# A global tracer instance for easy access
tracer = DtTracer()
