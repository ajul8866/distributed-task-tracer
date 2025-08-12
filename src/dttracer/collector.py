import time
from collections import defaultdict, deque
from threading import Lock

from .span import Span
from .settings import settings


class SpanCollector:
    """In-memory storage for collected spans."""

    def __init__(self, max_spans=10000):
        self._spans: deque[Span] = deque(maxlen=max_spans)
        self._span_index = {}
        self._trace_spans = defaultdict(list)
        self._lock = Lock()

    def add_span(self, span: Span):
        """Thread-safe method to add a span to the collector."""
        with self._lock:
            self._spans.append(span)
            self._span_index[span.context.span_id] = span
            self._trace_spans[span.context.trace_id].append(span)

    def get_span(self, span_id: str) -> Span | None:
        """Retrieve a specific span by its ID."""
        return self._span_index.get(span_id)

    def get_trace(self, trace_id: str) -> list[Span]:
        """Retrieve all spans belonging to a specific trace."""
        return sorted(self._trace_spans.get(trace_id, []), key=lambda s: s.start_time)

    def get_recent_spans(self, limit: int = 100) -> list[Span]:
        """Get the most recently finished spans."""
        with self._lock:
            # The main deque is already ordered by finish time, so we can just slice
            return list(self._spans)[-limit:]

    def clear(self):
        """Clear all collected spans."""
        with self._lock:
            self._spans.clear()
            self._span_index.clear()
            self._trace_spans.clear()


class Collector:
    """Main collector that aggregates spans and forwards them to exporters."""

    def __init__(self, span_collector: SpanCollector, exporters: list):
        self.span_collector = span_collector
        self.exporters = exporters
        self._lock = Lock()

    def add_span(self, span: Span):
        """Add a new span and notify all registered exporters."""
        self.span_collector.add_span(span)
        for exporter in self.exporters:
            try:
                exporter.export(span)
            except Exception as e:
                # An exporter failure should not bring down the tracer
                print(f"Error in exporter {exporter.__class__.__name__}: {e}")

    def get_trace(self, trace_id: str):
        """Retrieve a single trace by its ID."""
        return self.span_collector.get_trace(trace_id)

    def get_span(self, span_id: str):
        """Retrieve a single span by its ID."""
        return self.span_collector.get_span(span_id)

    def get_recent_spans(self, limit: int = 100):
        """Get a list of recent spans for the UI."""
        return self.span_collector.get_recent_spans(limit)

    def register_exporter(self, exporter):
        """Register a new exporter dynamically."""
        with self._lock:
            if exporter not in self.exporters:
                self.exporters.append(exporter)

    def shutdown(self):
        """Shut down the collector and all registered exporters."""
        for exporter in self.exporters:
            if hasattr(exporter, 'shutdown'):
                exporter.shutdown()
        self.span_collector.clear()


class CollectorSingleton:
    """
    A simple singleton to hold the Collector instance.
    This is useful for components like the TUI or web server that need
    access to the collected data but are not instantiated by the tracer.
    """
    _instance: Collector | None = None
    _lock = Lock()

    @classmethod
    def get_instance(cls) -> Collector:
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:  # Double-checked locking
                    raise RuntimeError("Collector has not been initialized.")
        return cls._instance

    @classmethod
    def initialize(cls, collector: Collector):
        """
        Initialize the singleton with a Collector instance.
        This should be called once, typically when the tracer starts.
        """
        with cls._lock:
            if cls._instance is not None:
                raise RuntimeError("Collector can only be initialized once.")
            cls._instance = collector

    @classmethod
    def shutdown_instance(cls):
        """Shut down the singleton collector instance."""
        if cls._instance:
            cls._instance.shutdown()
            cls._instance = None
