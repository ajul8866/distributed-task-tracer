"""Performance-specific exporter for dttracer.

Generates performance reports and metrics.
"""

import time
from typing import List, Dict, Any, Optional

from .base import Exporter
from ..span import Span
from ..settings import settings


class PerformanceExporter(Exporter):
    """Exports trace data focused on performance metrics."""

    def __init__(self, output_format: str = "log"):
        """Initialize the performance exporter.

        Args:
            output_format: The format for the performance report.
                Supported formats: 'log', 'prometheus'.
        """
        self.output_format = output_format.lower()
        if self.output_format not in ("log", "prometheus"):
            raise ValueError(
                "Invalid output_format. Supported formats are 'log' and 'prometheus'."
            )

    def export(self, spans: List[Span]) -> None:
        """Exports a list of spans as performance metrics.

        This method aggregates spans to create a performance report.
        It can print a human-readable summary to the logs or format
        the data for scraping by a Prometheus server.

        Args:
            spans: The list of spans to export.
        """
        if self.output_format == "log":
            self._log_performance_summary(spans)
        elif self.output_format == "prometheus":
            self._export_for_prometheus(spans)

    def _log_performance_summary(self, spans: List[Span]) -> None:
        """Generates and logs a human-readable performance summary."""
        if not spans:
            settings.logger.info("No spans to report for performance summary.")
            return

        stats: Dict[str, Dict[str, float]] = {}
        for span in spans:
            op_name = span.operation_name
            duration = span.end_time - span.start_time

            if op_name not in stats:
                stats[op_name] = {
                    "total_duration": 0.0,
                    "count": 0,
                    "min_duration": float("inf"),
                    "max_duration": 0.0,
                }

            stats[op_name]["total_duration"] += duration
            stats[op_name]["count"] += 1
            stats[op_name]["min_duration"] = min(stats[op_name]["min_duration"], duration)
            stats[op_name]["max_duration"] = max(stats[op_name]["max_duration"], duration)

        if not stats:
            return

        settings.logger.info("--- Performance Summary ---")
        for op_name, data in stats.items():
            avg_duration = data["total_duration"] / data["count"]
            settings.logger.info(
                f"Operation '{op_name}': "
                f"Count={data['count']}, "
                f"Avg Duration={avg_duration:.4f}s, "
                f"Min={data['min_duration']:.4f}s, "
                f"Max={data['max_duration']:.4f}s"
            )
        settings.logger.info("--------------------------")

    def _export_for_prometheus(self, spans: List[Span]) -> None:
        """Formats span metrics for Prometheus to scrape."""
        if not spans:
            settings.logger.debug("No spans to report for Prometheus exporter.")
            return

        stats: Dict[str, Dict[str, float]] = {}
        for span in spans:
            op_name = span.operation_name.replace(" ", "_").replace("/", "_")
            duration_ms = (span.end_time - span.start_time) * 1000
            tags = {
                "service_name": span.service_name,
                "operation_name": span.operation_name,
            }
            # Sanitize tag values for Prometheus format
            safe_tags = {
                k.replace(" ", "_"): str(v).replace(" ", "_").replace("\"", "\\"")
                for k, v in tags.items()
            }
            tag_str = ",".join([f'{k}="{v}"' for k, v in safe_tags.items()])

            duration_metric_name = f"dttracer_span_duration_ms{{ {tag_str} }}"
            count_metric_name = f"dttracer_span_count_total{{ {tag_str} }}"

            if duration_metric_name not in stats:
                stats[duration_metric_name] = 0
                stats[count_metric_name] = 0

            stats[duration_metric_name] = duration_ms
            stats[count_metric_name] += 1

        prometheus_metrics = [
            "# HELP dttracer_span_duration_ms The duration of a span in milliseconds."
            "# TYPE dttracer_span_duration_ms gauge"
            "# HELP dttracer_span_count_total The total count of spans."
            "# TYPE dttracer_span_count_total counter"
        ]

        for metric_name, value in stats.items():
            prometheus_metrics.append(f"{metric_name} {value}")

        output = "\n".join(prometheus_metrics)
        settings.logger.info(f"Prometheus metrics:\n{output}")
