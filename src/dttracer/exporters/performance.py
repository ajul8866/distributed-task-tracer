"""Performance Metrics Exporter

Collects and exports performance metrics from spans,
calculating timings, and identifying slow operations.
"""

import time
from collections import defaultdict
from typing import Dict, List, Any

from .base import BaseExporter
from ..span import Span


class PerformanceMetricsExporter(BaseExporter):
    """Exports performance metrics calculated from spans."""

    def __init__(self):
        self.metrics: Dict[str, List[float]] = defaultdict(list)
        self.span_counts: Dict[str, int] = defaultdict(int)

    def export(self, span: Span):
        """Collects performance data from a completed span."""
        if not span.end_time:
            # Do not export incomplete spans
            return

        duration = span.end_time - span.start_time
        operation_name = span.operation_name

        # Record duration
        self.metrics[operation_name].append(duration)
        self.span_counts[operation_name] += 1

        # If the span has tags, log them as potential performance factors
        if span.tags:
            print(f"[PerfExporter] Span '{span.span_id}' ({operation_name}) tags: {span.tags}")

    def get_summary(self) -> Dict[str, Any]:
        """Returns a summary of collected performance metrics."""
        summary = {}
        for op_name, durations in self.metrics.items():
            count = len(durations)
            total_time = sum(durations)
            avg_time = total_time / count if count > 0 else 0
            max_time = max(durations) if durations else 0
            min_time = min(durations) if durations else 0

            summary[op_name] = {
                "count": self.span_counts[op_name],
                "total_time_seconds": total_time,
                "avg_time_seconds": avg_time,
                "max_time_seconds": max_time,
                "min_time_seconds": min_time,
            }

        return summary

    def print_summary(self):
        """Prints the performance summary to the console."""
        summary = self.get_summary()
        if not summary:
            print("No performance metrics to report.")
            return

        print("\n--- Performance Metrics Summary ---")
        for op_name, stats in summary.items():
            print(f"Operation: {op_name}")
            print(f"  Count: {stats['count']}")
            print(f"  Total Time: {stats['total_time_seconds']:.4f}s")
            print(f"  Avg Time: {stats['avg_time_seconds']:.4f}s")
            print(f"  Max Time: {stats['max_time_seconds']:.4f}s")
            print(f"  Min Time: {stats['min_time_seconds']:.4f}s")
            print("-" * 20)
