"""Core tracing functionality for dttracer.

This module provides the main `Tracer` class, which is the primary
interface for creating spans and managing trace context.

The `get_tracer` function provides a singleton-like access to the
active tracer instance.
"""

import logging
import uuid
from typing import Any, Dict, Optional

from dttracer import context, settings
from dttracer.exporters.base import BaseExporter
from dttracer.span import Span

log = logging.getLogger(__name__)  # pylint: disable=invalid-name


class Tracer:
    """Manages the creation and lifecycle of spans within a trace."""

    def __init__(self, exporter: BaseExporter, service_name: Optional[str] = None):
        """Initialize the Tracer.

        Args:
            exporter: An instance of a class derived from BaseExporter to
                      handle the transmission of span data.
            service_name: The name of the service being traced.
        """
        self.exporter = exporter
        self.service_name = service_name or settings.get_default('service_name', 'dttracer-service')
        log.debug("Tracer initialized for service '%s'", self.service_name)

    def start_span(
        self,
        operation_name: str,
        parent: Optional[Span] = None,
        tags: Optional[Dict[str, Any]] = None,
    ) -> Span:
        """Start a new span.

        If a parent is specified, the new span's trace_id will be
        inherited from it. Otherwise, a new trace_id is generated.

        Args:
            operation_name: The name of the operation being traced (e.g., a function name).
            parent: The parent span for this new span.
            tags: A dictionary of initial tags for the span.

        Returns:
            The newly created and active Span.
        """
        if parent:
            trace_id = parent.trace_id
            parent_span_id = parent.span_id
        else:
            trace_id = uuid.uuid4().hex
            parent_span_id = None

        span = Span(
            operation_name=operation_name,
            trace_id=trace_id,
            parent_span_id=parent_span_id,
            service_name=self.service_name,
            tags=tags or {},
        )

        # Use the context manager to set the active span
        context.set_active_span(span)
        return span

    def finish_span(self, span: Span) -> None:
        """Finish a span and send it to the exporter.

        This method should only be called once per span. It is typically
        called by the span's `finish()` method or its context manager
        `__exit__`.

        Args:
            span: The span to finish.
        """
        if span.end_time is None:
            span.finish()
        self.exporter.export(span)


_tracer: Optional[Tracer] = None


def get_tracer() -> Tracer:
    """Get the global Tracer instance.

    Initializes a default tracer with a console exporter on the first call.

    Returns:
        The global Tracer instance.
    """
    global _tracer  # pylint: disable=global-statement
    if _tracer is None:
        from dttracer.exporters import ConsoleExporter

        _tracer = Tracer(exporter=ConsoleExporter())
    return _tracer


def set_tracer(tracer: Tracer) -> None:
    """Set the global Tracer instance.

    This allows applications to inject a custom-configured tracer.

    Args:
        tracer: The Tracer instance to use.
    """
    global _tracer  # pylint: disable=global-statement
    _tracer = tracer
    log.debug("Global tracer instance has been set.")
