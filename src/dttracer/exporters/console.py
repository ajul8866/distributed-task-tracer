from ..span import Span
from .base import BaseExporter

class ConsoleExporter(BaseExporter):
    def _export_span(self, span: Span):
        duration_ms = span.duration_ms if span.end_time else 'N/A'
        print(
            f"[SPAN] {span.name} | "
            f"ID: {span.span_id} | "
            f"Trace: {span.trace_id} | "
            f"Duration: {duration_ms}ms"
        )
        for event in span.events:
            print(f"  - [EVENT] {event.name}")

    def shutdown(self):
        print("\n[ConsoleExporter] Shutting down.")
        super().shutdown()
        print("[ConsoleExporter] Shutdown complete.")
