"""Prometheus metrics exporter for dttracer."""

import time
from prometheus_client import start_http_server, Summary, Histogram, Gauge, Counter

from dttracer.exporters.base import BaseExporter, Span


class PrometheusExporter(BaseExporter):
    """Exports span and performance metrics to a Prometheus server."""

    def __init__(self, port: int = 8000):
        self.port = port
        self.spans_processed = Counter('dttracer_spans_processed_total', 'Total number of spans processed')
        self.span_duration = Histogram('dttracer_span_duration_seconds', 'Time spent processing spans')
        self.active_tasks = Gauge('dttracer_active_tasks', 'Number of currently active tasks')

    def export(self, span: Span):
        """Export a single span to Prometheus metrics."""
        start_time = time.time()
        self.spans_processed.inc()
        
        # Calculate duration in seconds
        duration = (span.end_time - span.start_time) / 1e9
        self.span_duration.observe(duration)

        # Example of a dynamic gauge for active tasks per operation
        # This assumes a convention where the operation name ends with '.start' or '.end'
        if span.operation_name.endswith('.start'):
            self.active_tasks.inc()
        elif span.operation_name.endswith('.end'):
            self.active_tasks.dec()

        # A more realistic implementation would involve creating and managing
        # Histogram/Gauge objects for each unique operation name.
        # For simplicity, we are using generic metrics here.

        # Placeholder for more complex metric extraction, e.g., from span.tags
        # if 'error' in span.tags:
        #     error_counter.labels(error_type=span.tags['error']).inc()

    def start(self):
        """Start the Prometheus HTTP server."""
        start_http_server(self.port)

    def shutdown(self):
        """Shutdown the exporter."""
        # prometheus_client does not provide a shutdown function for the HTTP server.
        pass
