import time
from collections import defaultdict
from typing import Dict, List

from .span import Span, SpanKind
from .exporters.base import BaseExporter
from .transport import Transport
from .context import ContextManager, get_current_context

class TraceCollector:
    def __init__(self, exporters: List[BaseExporter], transport: Transport):
        self.exporters = exporters
        self.transport = transport
        self.spans: Dict[str, Span] = {}
        self.trace_roots: Dict[str, Span] = {}
        self._finished_spans = []
        self.context_manager = ContextManager(self)
        # Track active spans for potential cleanup
        self._active_spans: Dict[str, Span] = {}

    def start_span(self, trace_id: str, span_id: str, parent_span_id: str = None, operation_name: str = None, kind: SpanKind = SpanKind.INTERNAL, tags: dict = None, start_time: float = None) -> Span:
        if start_time is None:
            start_time = time.time()

        span = Span(trace_id, span_id, parent_span_id, operation_name, kind, tags, start_time)
        self.spans[span_id] = span
        self._active_spans[span_id] = span

        # If this is a root span, register it
        if parent_span_id is None:
            self.trace_roots[trace_id] = span

        # Inject context for propagation
        self.context_manager.inject(span)

        return span

    def finish_span(self, span_id: str, end_time: float = None):
        span = self.spans.get(span_id)
        if span and span.end_time is None:
            span.finish(end_time)
            self._finished_spans.append(span)
            self._active_spans.pop(span_id, None)

    def add_trace(self, span_data: dict):
        # This method is for receiving spans from other processes
        span = Span.from_dict(span_data)
        self.spans[span.span_id] = span
        if span.end_time is not None:
            self._finished_spans.append(span)
        else:
            self._active_spans[span.span_id] = span

        if span.parent_span_id is None:
            self.trace_roots[span.trace_id] = span

    def flush(self):
        if not self._finished_spans:
            return

        # Group finished spans by trace ID
        traces_to_export = defaultdict(list)
        for span in self._finished_spans:
            traces_to_export[span.trace_id].append(span)

        for exporter in self.exporters:
            for trace_id, spans in traces_to_export.items():
                exporter.export(trace_id, spans)

        self._finished_spans.clear()

    def shutdown(self):
        # Finish any active spans to avoid dangling traces on shutdown
        for span_id, span in list(self._active_spans.items()):
            if span.end_time is None:
                self.finish_span(span_id)
        
        # Final flush to ensure all data is sent
        self.flush()

        for exporter in self.exporters:
            if hasattr(exporter, 'shutdown'):
                exporter.shutdown()
        
        if hasattr(self.transport, 'shutdown'):
            self.transport.shutdown()
