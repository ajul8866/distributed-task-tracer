"""Prometheus metrics exporter.

This exporter exposes tracing metrics in a format that can be scraped by a
Prometheus server. It provides metrics for span duration, count, and
error status, allowing for powerful monitoring and alerting.
"""

import logging
import time
from typing import Any, Dict, List, Optional

try:
    from prometheus_client import Counter, Histogram, Gauge, start_http_server, REGISTRY, CollectorRegistry
except ImportError:
    # Fallback for when prometheus_client is not installed
    Counter = None
    Histogram = None
    Gauge = None
    start_http_server = None
    REGISTRY = None
    CollectorRegistry = None

from .base import Exporter


logger = logging.getLogger(__name__)


class PrometheusExporter(Exporter):
    """Exports trace data as Prometheus metrics.

    This exporter starts an HTTP server to expose a /metrics endpoint.
    Prometheus can then scrape this endpoint to collect monitoring data.
    """

    def __init__(self, port: int = 8000, address: str = '0.0.0.0', registry: Optional[CollectorRegistry] = None):
        """Initialize the Prometheus exporter.

        Args:
            port: The port for the HTTP server to listen on.
            address: The address to bind the server to.
            registry: A custom Prometheus registry. If None, the default global registry is used.
        """
        if not all([Counter, Histogram, Gauge, start_http_server, REGISTRY, CollectorRegistry]):
            raise ImportError(
                "The 'prometheus-client' library is required to use the PrometheusExporter. "
                "Please install it with 'pip install prometheus-client'."
            )

        self.port = port
        self.address = address
        self._server_started = False
        
        self._registry = registry if registry is not None else REGISTRY
        
        # Define metrics
        # NOTE: Metric names must be unique within a registry.
        self._span_duration = Histogram(
            'dttracer_span_duration_seconds',
            'Duration of completed spans in seconds.',
            ['service_name', 'operation_name', 'status_code'],
            registry=self._registry
        )
        self._span_count = Counter(
            'dttracer_spans_total',
            'Total number of spans created.',
            ['service_name', 'operation_name', 'status_code'],
            registry=self._registry
        )
        self._error_count = Counter(
            'dttracer_spans_errors_total',
            'Total number of spans that ended in an error.',
            ['service_name', 'operation_name', 'error_code'],
            registry=self._registry
        )
        self._active_spans = Gauge(
            'dttracer_active_spans',
            'Current number of active spans.',
            ['service_name'],
            registry=self._registry
        )

    def start(self):
        """Start the Prometheus HTTP server."""
        if self._server_started:
            logger.warning("Prometheus exporter server is already running on %s:%s.", self.address, self.port)
            return
        
        try:
            start_http_server(self.port, addr=self.address, registry=self._registry)
            self._server_started = True
            logger.info("Prometheus exporter started on http://%s:%s", self.address, self.port)
        except OSError as e:
            logger.error("Failed to start Prometheus exporter on %s:%s: %s", self.address, self.port, e)
            self._server_started = False

    def export(self, spans: List[Dict[str, Any]]) -> None:
        """Process a list of spans and update Prometheus metrics.

        For each span, it updates the duration histogram, span counter,
        error counter, and active span gauge.
        """
        for span in spans:
            try:
                service_name = span.get('service_name', 'unknown_service')
                operation_name = span.get('operation_name', 'unknown_operation')
                start_time = span.get('start_time_ns')
                end_time = span.get('end_time_ns')
                status = span.get('status', 'ok') # 'ok', 'error'
                error_code = span.get('error_code', 'UNKNOWN')

                labels = {
                    'service_name': service_name,
                    'operation_name': operation_name,
                    'status_code': status
                }

                # Update duration histogram for completed spans
                if start_time and end_time:
                    duration_seconds = (end_time - start_time) / 1e9
                    self._span_duration.labels(**labels).observe(duration_seconds)

                # Increment total span counter
                self._span_count.labels(**labels).inc()

                # If the span has an error, increment the error counter
                if status == 'error':
                    self._error_count.labels(
                        service_name=service_name,
                        operation_name=operation_name,
                        error_code=error_code
                    ).inc()
                
            except Exception as e:
                logger.error("Failed to process span for Prometheus exporter: %s", e)
                logger.debug("Span data: %s", span)

    def update_active_spans(self, active_spans_data: Dict[str, int]) -> None:
        """Updates the gauge for currently active spans.
        
        This method would typically be called periodically by the tracer
        to reflect the number of in-flight operations.
        """
        for service_name, count in active_spans_data.items():
            self._active_spans.labels(service_name=service_name).set(count)

    def close(self) -> None:
        """Clean up resources.

        This exporter runs an HTTP server in a background thread managed by
        prometheus_client. There isn't a clean way to stop it without
        exiting the application, so this method just logs a message.
        """
        logger.info("Prometheus exporter closed. Note: the HTTP server thread may not terminate until application exit.")
