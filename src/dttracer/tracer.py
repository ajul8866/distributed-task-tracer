"""Core tracing logic for the dttracer library."""

import os
import uuid
import logging
from typing import Optional, Dict, Any

from dttracer.span import Span, SpanKind, SpanStatus
from dttracer.context import SpanContext, _CURRENT_CONTEXT
from dttracer.transport import NoOpTransport
from dttracer.settings import TRACED_SPAN_KINDS

log = logging.getLogger(__name__)


class Tracer:
    """Manages the creation and lifecycle of spans.

    The tracer is the main entry point for creating spans and interacting
    with the tracing context. It's configured with a transport mechanism to
    send spans to a collector.
    """

    def __init__(self, transport):
        self.transport = transport
        self._process_id = str(os.getpid())

    def reestablish_context(self):
        """Re-establishes the tracing context from the environment.

        This is typically used when a child process is spawned by a traced
        parent process. The parent injects the context into the child's
        environment variables, and this function will read them to ensure the
        child continues the same trace.
        """
        header = os.environ.get('DTTRACER_TRACE_PARENT')
        if header:
            log.debug("Re-establishing trace context from DTTRACER_TRACE_PARENT env var.")
            new_context = SpanContext.from_header(header)
            if new_context:
                # Set the globally active context for this process.
                _CURRENT_CONTEXT.set(new_context)

    def start_span(
        self,
        name: str,
        kind: SpanKind = SpanKind.INTERNAL,
        parent_context: Optional[SpanContext] = None,
        attributes: Optional[Dict[str, Any]] = None
    ) -> Span:
        """Starts a new span.

        Args:
            name: The name of the span, typically the operation name.
            kind: The type of span (e.g., client, server, internal).
            parent_context: An optional parent context to associate with this span.
                           If None, it will use the current active context.
            attributes: A dictionary of initial attributes to set on the span.

        Returns:
            A new, active Span object.
        """
        if kind not in TRACED_SPAN_KINDS:
            log.debug(f"Skipping span '{name}' of kind '{kind}' as it's not configured for tracing.")
            # Return a No-Op span to prevent costly instrumentation
            return Span(noop=True)

        parent_ctx = parent_context or _CURRENT_CONTEXT.get()
        trace_id = parent_ctx.trace_id if parent_ctx else str(uuid.uuid4())
        span_id = str(uuid.uuid4())

        new_context = SpanContext(
            trace_id=trace_id,
            span_id=span_id,
            is_remote=False
        )

        span = Span(
            name=name,
            context=new_context,
            parent_context=parent_ctx,
            kind=kind,
            process_id=self._process_id,
            attributes=attributes or {}
        )

        # This makes the span the 'active' one for any subsequent calls
        _CURRENT_CONTEXT.set(new_context)
        log.debug(f"Started new span: {name} (trace_id={trace_id}, span_id={span_id})")
        return span

    def finish_span(self, span: Span, status: SpanStatus = SpanStatus.OK, error: Optional[BaseException] = None):
        """Finishes a span and sends it to the configured transport."""
        if span.is_finished:
            log.warning("Attempted to finish an already finished span.")
            return

        span.finish(status=status, error=error)
        self.transport.send(span)

        # If the finished span was the active one, restore the parent context
        current = _CURRENT_CONTEXT.get()
        if current and current.span_id == span.context.span_id:
            if span.parent_context:
                _CURRENT_CONTEXT.set(span.parent_context)
            else:
                _CURRENT_CONTEXT.remove()

    def close(self):
        """Flushes any pending spans and closes the transport."""
        log.info("Closing tracer and flushing pending spans.")
        self.transport.close()
