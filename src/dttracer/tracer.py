"""Core tracing functionality for the dttracer library."""

import contextlib
import uuid
import time
import threading
import os
from typing import Dict, Any, Optional, List

from .span import Span, SpanKind
from .context import (
    get_current_span,
    set_current_span,
    generate_span_id,
    generate_trace_id,
    ContextCarrier,
)
from .transport import Transport
from .logger import logger


class Tracer:
    """The central tracer for creating and managing spans."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        """Implement a singleton pattern for the Tracer."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(
        self,
        service_name: str = "dttracer-python",
        transport: Optional[Transport] = None,
    ):
        if hasattr(self, "_initialized"):
            return

        self._service_name = service_name
        self._transport = transport
        self._spans: Dict[str, Span] = {}
        self._root_span_id: Optional[str] = None
        self._trace_id: Optional[str] = None
        self._lock = threading.Lock()
        self._initialized = True
        self._instrumented_thread_pools = set()

        # Initialize a root span for the process itself
        self._trace_id = generate_trace_id()
        self.start_root_span()

    def start_root_span(self, name: Optional[str] = None):
        """Starts the main root span for the current process."""
        self._root_span_id = generate_span_id()
        op_name = name or self._service_name
        span = Span(
            trace_id=self._trace_id,
            span_id=self._root_span_id,
            parent_span_id=None,
            operation_name=op_name,
            start_time=time.time_ns(),
            kind=SpanKind.INTERNAL,
            tags={
                "service.name": self._service_name,
                "process.pid": os.getpid(),
            },
        )
        with self._lock:
            self._spans[self._root_span_id] = span
        set_current_span(span)
        logger.info(f"Started root span '{op_name}' with trace_id {self._trace_id}")

    def start_span(
        self,
        operation_name: str,
        parent_span: Optional[Span] = None,
        kind: SpanKind = SpanKind.INTERNAL,
        tags: Optional[Dict[str, Any]] = None,
    ) -> Span:
        """Starts a new span."""
        if parent_span is None:
            parent_span = get_current_span()

        trace_id = parent_span.trace_id if parent_span else self._trace_id
        parent_span_id = parent_span.span_id if parent_span else self._root_span_id

        new_span = Span(
            trace_id=trace_id,
            span_id=generate_span_id(),
            parent_span_id=parent_span_id,
            operation_name=operation_name,
            start_time=time.time_ns(),
            kind=kind,
            tags=tags or {},
        )

        with self._lock:
            self._spans[new_span.span_id] = new_span
        set_current_span(new_span)
        logger.debug(f"Started span '{operation_name}' with span_id {new_span.span_id}")

        return new_span

    def finish_span(self, span: Optional[Span] = None, error: Optional[Exception] = None):
        """Finishes a given span."""
        span_to_finish = span or get_current_span()
        if not span_to_finish:
            logger.warning("Attempted to finish a span when none was active.")
            return

        span_to_finish.finish(error=error)

        with self._lock:
            if self._transport:
                self._transport.send_span(span_to_finish)
            # Optional: Remove from in-memory store to save memory
            # self._spans.pop(span_to_finish.span_id, None)

        # Restore the parent span as the current context
        if span_to_finish.parent_span_id and span_to_finish.parent_span_id != self._root_span_id:
            parent_span = self.get_span(span_to_finish.parent_span_id)
            set_current_span(parent_span)
        else:
            # If we finish the last child of the root span, re-set the root as current
            set_current_span(self.get_span(self._root_span_id))

        logger.debug(f"Finished span '{span_to_finish.operation_name}'")

    def get_span(self, span_id: str) -> Optional[Span]:
        """Retrieves a span by its ID."""
        with self._lock:
            return self._spans.get(span_id)

    def inject_context(self, carrier: ContextCarrier):
        """Injects the current tracing context into a carrier."""
        current_span = get_current_span()
        if not current_span:
            return
        carrier.set(
            "trace_id",
            current_span.trace_id,
        )
        carrier.set("parent_span_id", current_span.span_id)

    def extract_context(self, carrier: ContextCarrier) -> Optional[Span]:
        """Extracts tracing context from a carrier and creates a context span."""
        trace_id = carrier.get("trace_id")
        parent_span_id = carrier.get("parent_span_id")
        if not trace_id or not parent_span_id:
            return None

        # This represents a 'dummy' span that just holds the context.
        # It won't be sent to the backend.
        return Span(
            trace_id=trace_id,
            span_id=parent_span_id,
            parent_span_id=None,
            operation_name="(context-holder)",
        )

    def shutdown(self):
        """Flushes all remaining spans and shuts down the tracer."""
        logger.info("Shutting down tracer...")
        # Finish the root span
        root_span = self.get_span(self._root_span_id)
        if root_span:
            self.finish_span(root_span)

        if self._transport:
            # Ensure all spans are sent before shutting down
            self._transport.flush()
            self._transport.shutdown()

    def instrument_thread_pool(self, executor: 'ThreadPoolExecutor'):
        """
        Instruments a ThreadPoolExecutor to propagate context to submitted tasks.

        This monkey-patches the `submit` method of the executor.
        """
        # Check if already instrumented to avoid double-patching
        if id(executor) in self._instrumented_thread_pools:
            return

        logger.debug(f"Instrumenting ThreadPoolExecutor {id(executor)}")
        original_submit = executor.submit

        def traced_submit(fn, *args, **kwargs):
            # Capture the current span context from the submitting thread
            parent_span = get_current_span()

            def wrapped_fn(*inner_args, **inner_kwargs):
                # Set the captured context as the active span in the new thread
                set_current_span(parent_span)
                try:
                    return fn(*inner_args, **inner_kwargs)
                finally:
                    # Clean up the context after the function completes
                    set_current_span(None)

            return original_submit(wrapped_fn, *args, **kwargs)

        executor.submit = traced_submit
        self._instrumented_thread_pools.add(id(executor))


@contextlib.contextmanager
def trace(
    operation_name: str,
    kind: SpanKind = SpanKind.INTERNAL,
    tags: Optional[Dict[str, Any]] = None,
):
    """A context manager for creating and finishing spans automatically."""
    tracer = Tracer()
    span = tracer.start_span(operation_name=operation_name, kind=kind, tags=tags)
    error = None
    try:
        yield span
    except Exception as e:
        error = e
        raise
    finally:
        tracer.finish_span(span, error=error)
