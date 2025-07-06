import json
from collections import defaultdict
from typing import Any, Dict, List, Tuple

from ..collector import Collector
from ..settings import get_settings


class ViewController:
    """Manages the state and data for the Web UI."""

    def __init__(self, collector: Collector):
        self._collector = collector
        self._settings = get_settings()
        self._spans = {}
        self._task_graph = defaultdict(list)
        self._refresh_data()

    def _refresh_data(self):
        """Refreshes internal state with data from the collector."""
        self._spans = {span_id: span.to_dict() for span_id, span in self._collector.spans.items()}
        self._build_task_graph()

    def _build_task_graph(self):
        """Builds a graph representation of the spans for visualization."""
        self._task_graph = defaultdict(list)
        for span in self._spans.values():
            parent_id = span.get('parent_id')
            if parent_id and parent_id in self._spans:
                self._task_graph[parent_id].append(span['span_id'])
            # Ensure all spans are in the graph, even if they have no children
            if span['span_id'] not in self._task_graph:
                self._task_graph[span['span_id']] = []
                
    def get_spans(self) -> List[Dict]:
        """Returns all spans."""
        return list(self._spans.values())

    def get_span_details(self, span_id: str) -> Dict | None:
        """Returns detailed information for a specific span."""
        return self._spans.get(span_id)

    def get_task_graph(self) -> Dict[str, List[str]]:
        """Returns the task graph."""
        return dict(self._task_graph)

    def get_trace(self, trace_id: str) -> List[Dict]:
        """Returns all spans associated with a given trace ID."""
        return [span for span in self._spans.values() if span['trace_id'] == trace_id]

    def get_logs_for_span(self, span_id: str) -> List[Dict]:
        """Returns all logs for a given span ID."""
        span = self._spans.get(span_id)
        if not span:
            return []
        return span.get('logs', [])

    def get_error_summary(self) -> List[Dict]:
        """Returns a summary of all spans that have errors."""
        errors = []
        for span in self._spans.values():
            if span.get('status') == 'error':
                errors.append({
                    'span_id': span['span_id'],
                    'trace_id': span['trace_id'],
                    'operation_name': span['operation_name'],
                    'error_message': span.get('error_message', 'Unknown error')
                })
        return errors

    def get_performance_metrics(self) -> List[Tuple[str, float]]:
        """Calculates and returns a sorted list of span durations."""
        durations = []
        for span in self._spans.values():
            duration = span.get('duration_ms')
            if duration is not None:
                durations.append((span['operation_name'], duration))
        return sorted(durations, key=lambda x: x[1], reverse=True)
        
    def handle_request(self, path: str) -> Tuple[Any, Dict[str, str]]:
        """Routes a UI request to the appropriate handler."""
        handlers = {
            '/spans': self.get_spans,
            '/graph': self.get_task_graph,
            '/errors': self.get_error_summary,
            '/performance': self.get_performance_metrics,
        }
        
        self._refresh_data() # Get latest data for each request

        if path in handlers:
            return handlers[path](), {'Content-Type': 'application/json'}
        
        # Handle dynamic paths
        if path.startswith('/span/'):
            span_id = path.split('/')[-1]
            data = self.get_span_details(span_id)
            return data, {'Content-Type': 'application/json'}
        if path.startswith('/logs/'):
            span_id = path.split('/')[-1]
            data = self.get_logs_for_span(span_id)
            return data, {'Content-Type': 'application/json'}
        if path.startswith('/trace/'):
            trace_id = path.split('/')[-1]
            data = self.get_trace(trace_id)
            return data, {'Content-Type': 'application/json'}

        # Default to 404 if path is not found
        return ({"error": "Endpoint not found"}, {'Content-Type': 'application/json'})
