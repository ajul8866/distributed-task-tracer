import time
import statistics
from typing import Dict, Any, List

from dttracer.tracer import Span
from dttracer.exporters.base import Exporter
from dttracer.logger import get_logger

logger = get_logger(__name__)

class PerformanceExporter(Exporter):
    """An exporter that processes spans to generate performance metrics."""

    def __init__(self):
        self.spans: List[Span] = []
        logger.info("Performance exporter initialized.")

    def export(self, span: Span) -> None:
        # In a real system, this might push to a metrics system like Prometheus.
        # For now, we'll store it in memory for on-demand analysis.
        self.spans.append(span)
        if span.tags.get("error"):
            logger.warning(f"Captured error in span '{span.operation_name}' (trace_id: {span.trace_id})")

    def get_metrics_summary(self, trace_id: Optional[str] = None) -> Dict[str, Any]:
        """Generates a summary of performance metrics from collected spans."""
        source_spans = self.spans
        if trace_id:
            source_spans = [s for s in self.spans if s.trace_id == trace_id]
            if not source_spans:
                return {"error": f"No spans found for trace_id: {trace_id}"}

        if not source_spans:
            return {"message": "No spans collected to analyze."}

        # Group spans by operation_name
        operation_groups: Dict[str, List[Span]] = {}
        for sp in source_spans:
            operation_groups.setdefault(sp.operation_name, []).append(sp)

        # Calculate metrics
        report = {"total_spans": len(source_spans)}
        operation_metrics = {}
        for op_name, spans_in_op in operation_groups.items():
            durations = [s.duration for s in spans_in_op if s.duration is not None]
            error_count = sum(1 for s in spans_in_op if s.tags.get("error"))

            if not durations:
                continue

            metric = {
                "count": len(spans_in_op),
                "error_count": error_count,
                "total_duration_s": sum(durations),
                "avg_duration_s": statistics.mean(durations),
                "min_duration_s": min(durations),
                "max_duration_s": max(durations),
                "median_duration_s": statistics.median(durations),
            }
            # Stdev is not meaningful with a single data point
            if len(durations) > 1:
                metric["stdev_duration_s"] = statistics.stdev(durations)
            else:
                metric["stdev_duration_s"] = 0.0
            operation_metrics[op_name] = metric

        report["operations"] = operation_metrics

        # Overall statistics
        all_durations = [d for m in operation_metrics.values() for d in [m.get("avg_duration_s")]]
        if all_durations:
            report["overall_avg_duration_s"] = statistics.mean(all_durations)
            report["total_error_count"] = sum(m.get("error_count", 0) for m in operation_metrics.values())

        return report

    def get_latest_span(self) -> Span:
        if not self.spans:
            raise ValueError("No spans have been exported yet.")
        return self.spans[-1]
