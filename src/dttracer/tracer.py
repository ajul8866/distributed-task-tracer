import contextlib
import logging
import uuid
from typing import Generator, Optional

from .context import set_span, current_span, Context
from .logger import DTTLogHandler


# A module-level logger to avoid recursion if the tracer's own logging
# is configured to use the DTTLogHandler.
_internal_logger = logging.getLogger(__name__)


class Span:
    """
    Represents a single operation (a 'span') in a distributed trace.

    A span contains timing information, metadata, and can have a parent span,
    forming a tree-like structure of operations.
    """
    def __init__(self, operation_name: str, parent: Optional['Span'] = None):
        self.operation_name = operation_name
        self.span_id = uuid.uuid4()
        self.parent = parent

        if parent:
            self.trace_id = parent.trace_id
            self._context = parent._context.with_span(self)
        else:
            self.trace_id = uuid.uuid4()
            self._context = Context(trace_id=self.trace_id, span_id=self.span_id)

    @property
    def context(self) -> Context:
        """Returns the tracing context for this span."""
        return self._context

    def to_dict(self) -> dict:
        """Serializes the span's metadata to a dictionary."""
        return {
            "operation_name": self.operation_name,
            "trace_id": str(self.trace_id),
            "span_id": str(self.span_id),
            "parent_span_id": str(self.parent.span_id) if self.parent else None,
        }


class Tracer:
    """
    Main interface for creating and managing spans.

    The `Tracer` is the entry point for creating new spans. It provides a
    context manager `start_span` to automatically manage the lifecycle of a span
    and its associated context.
    """
    def __init__(self):
        self._handlers = []
        # Add the default console logger
        console_handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - [%(dttracer_trace_id)s:%(dttracer_span_id)s] - %(message)s'
        )
        console_handler.setFormatter(formatter)
        self._handlers.append(DTTLogHandler())
        self._handlers.append(console_handler)

        self.root_logger = logging.getLogger()
        self.root_logger.setLevel(logging.INFO)
        # Add our custom handler to the root logger to capture all logs
        # but check if it's already added to prevent duplication.
        if not any(isinstance(h, DTTLogHandler) for h in self.root_logger.handlers):
            self.root_logger.addHandler(DTTLogHandler())

    def start_span(self, operation_name: str) -> Generator[Span, None, None]:
        """
        A context manager for starting a new span.

        It sets the new span as the active one in the current context for
        the duration of the `with` block, and then restores the previous context.
        """
        parent_span = current_span()
        new_span = Span(operation_name, parent=parent_span)

        token = set_span(new_span)
        try:
            _internal_logger.info(f"Starting span: {new_span.operation_name} (trace_id: {new_span.trace_id}, span_id: {new_span.span_id})")
            yield new_span
        finally:
            _internal_logger.info(f"Finishing span: {new_span.operation_name}")
            set_span(token) # Restore the previous span

    @contextlib.contextmanager
    def trace(self, operation_name: str):
        """Alias for `start_span` for more ergonomic use."""
        with self.start_span(operation_name) as span:
            yield span


# A global, default tracer instance.
default_tracer = Tracer()
trace = default_tracer.trace
