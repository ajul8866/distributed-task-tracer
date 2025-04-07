"""Performance profiling exporter.

Exports trace data to performance profiling tools or formats,
allowing for deeper analysis of task execution characteristics.
"""

import logging
from typing import Any, Dict, List, Optional

from ..exporters.base import Exporter, Span

log = logging.getLogger(__name__)

# Define custom logger for performance exporter
perf_logger = logging.getLogger("dttracer.exporter.performance")


class PerformanceProfiler(Exporter):
    """Exports spans in a format suitable for performance profiling.

    This exporter can be configured to target different profiling tools or
    output raw data for custom analysis. By default, it formats spans
    to a human-readable representation and logs them, but it can be
    extended to integrate with specific profilers.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initializes the PerformanceProfiler.

        Args:
            config: A dictionary of configuration options for the exporter.
        """
        super().__init__(config=config or {})
        self.spans: List[Span] = []
        self.operation_counts: Dict[str, int] = {}
        perf_logger.info("Performance profiler initialized.")

    def export(self, spans: List[Span]) -> None:
        """Processes and records spans for performance analysis.

        For this example, it aggregates statistics and logs a summary.
        In a real-world scenario, this method might:
        - Generate a pstat file for `cProfile`.
        - Write data in a format for a flamegraph tool (e.g., `flamegraph.pl`).
        - Send data to an external APM service's performance profiling endpoint.

        Args:
            spans: A list of Span objects to be exported.
        """
        perf_logger.debug("Exporting %d spans for performance profiling.", len(spans))
        self.spans.extend(spans)
        for span in spans:
            self.operation_counts[span.operation_name] = self.operation_counts.get(span.operation_name, 0) + 1

        # Log a summary of performance data
        perf_logger.info("Performance profiling summary:")
        for op_name, count in sorted(self.operation_counts.items()):
            perf_logger.info("  - Operation '%s': %d executions", op_name, count)

    def flush(self) -> None:
        """Flushes any buffered data to the profiling backend.

        This method ensures that all collected spans are processed and
        written out. For this simple implementation, the data is logged
        during `export`, so `flush` is a no-op. It would be critical
        for exporters that batch data before sending.
        """
        perf_logger.debug("Flushing performance profiler.")
        # In a real implementation, this would send aggregated data to a tool.
        # For now, we just clear our internal state.
        self.spans.clear()
        self.operation_counts.clear()
        perf_logger.info("Performance profiler flushed.")
