import time
import statistics
from typing import List, Dict

from .base import BaseExporter
from ..span import Span
from ..settings import PERFORMANCE_ANALYSIS_THRESHOLD_MS

class PerformanceExporter(BaseExporter):
    def __init__(self):
        self.metrics = {}

    def export(self, trace_id: str, spans: List[Span]):
        # Filter for completed spans with a non-None end_time
        completed_spans = [s for s in spans if s.end_time is not None]
        if not completed_spans:
            return
            
        trace_metrics = self._calculate_trace_metrics(completed_spans)
        self.metrics[trace_id] = trace_metrics
        self._print_slow_operations(completed_spans)
        self._print_trace_summary(trace_id, trace_metrics)

    def _calculate_trace_metrics(self, spans: List[Span]) -> Dict:
        durations = [span.duration for span in spans]
        total_duration = max(durations) if spans else 0

        # Calculate span counts by kind
        span_counts = {}
        for span in spans:
            kind_name = span.kind.name if span.kind else 'UNKNOWN'
            span_counts[kind_name] = span_counts.get(kind_name, 0) + 1
            
        return {
            'total_spans': len(spans),
            'total_duration_ms': total_duration * 1000,
            'span_counts': span_counts,
            'average_span_duration_ms': statistics.mean(durations) * 1000 if durations else 0,
        }

    def _print_slow_operations(self, spans: List[Span]):
        slow_spans = [
            span for span in spans 
            if (span.duration * 1000) > PERFORMANCE_ANALYSIS_THRESHOLD_MS
        ]

        if not slow_spans:
            return

        print("\n--- Performance Analysis: Slow Operations ---")
        for span in sorted(slow_spans, key=lambda s: s.duration, reverse=True):
            print(
                f"- '{span.operation_name}' took {span.duration * 1000:.2f}ms "
                f"(Trace: {span.trace_id}, Span: {span.span_id})"
            )
        print("-------------------------------------------------")
        
    def _print_trace_summary(self, trace_id: str, metrics: Dict):
        print(f"\n--- Performance Summary for Trace {trace_id} ---")
        print(f"  Total duration: {metrics['total_duration_ms']:.2f}ms")
        print(f"  Total spans: {metrics['total_spans']}")
        print(f"  Average span duration: {metrics['average_span_duration_ms']:.2f}ms")
        print("  Span breakdown:")
        for kind, count in metrics['span_counts'].items():
            print(f"    - {kind}: {count}")
        print("--------------------------------------------")
