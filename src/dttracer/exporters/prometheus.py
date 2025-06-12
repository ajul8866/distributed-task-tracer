import time
from prometheus_client import start_http_server, Counter, Histogram, Gauge, CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST

from .base import BaseExporter
from ..span import Span


class PrometheusExporter(BaseExporter):
    """Exports span and performance metrics in the Prometheus format."""

    def __init__(self, port: int = 8000):
        """
        Initializes the Prometheus exporter.

        Args:
            port: The port to expose the metrics endpoint on.
        """
        self._port = port
        self._registry = CollectorRegistry()
        self._init_metrics()

    def _init_metrics(self):
        """Initializes the Prometheus metric definitions."""
        self._spans_total = Counter(
            'dttracer_spans_total',
            'Total number of traced spans',
            ['service_name', 'operation_name'],
            registry=self._registry
        )

        self._span_duration = Histogram(
            'dttracer_span_duration_seconds',
            'Duration of traced spans in seconds',
            ['service_name', 'operation_name'],
            registry=self._registry
        )

        self._spans_active = Gauge(
            'dttracer_spans_active',
            'Number of currently active spans',
            ['service_name', 'operation_name'],
            registry=self._registry
        )

        self._spans_error_total = Counter(
            'dttracer_spans_error_total',
            'Total number of traced spans that resulted in an error',
            ['service_name', 'operation_name'], 'error_type',
            registry=self._registry
        )

    def export(self, span: Span):
        """Exports a single span as Prometheus metrics."""
        if not span.end_time:
            # This is an active span, increment the gauge
            self._spans_active.labels(
                service_name=span.service_name,
                operation_name=span.operation_name
            ).inc()
            return

        # This is a finished span, record duration and totals
        duration_seconds = (span.end_time - span.start_time) / 1e9

        self._spans_total.labels(
            service_name=span.service_name,
            operation_name=span.operation_name
        ).inc()

        self._span_duration.labels(
            service_name=span.service_name,
            operation_name=span.operation_name
        ).observe(duration_seconds)

        if span.status.code != 0:
            self._spans_error_total.labels(
                service_name=span.service_name,
                operation_name=span.operation_name,
                error_type=span.status.message or 'Unknown'
            ).inc()

    def run_server(self):
        """Starts the Prometheus HTTP server."""
        start_http_server(self._port, registry=self._registry)
        print(f"Prometheus exporter started on port {self._port}")
