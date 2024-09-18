"""A simple exporter that prints span data to the console."""
from typing import List

from dttracer.exporters.base import Exporter
from dttracer.span import Span


class ConsoleExporter(Exporter):
    """Exports trace data by printing it to the console."""

    def export(self, spans: List[Span]) -> None:
        """Prints the details of each span to stdout."""
        for span in spans:
            print(f"[SPAN] {span.trace_id}:{span.span_id}")
            print(f"  - name: {span.operation_name}")
            print(f"  - start_time: {span.start_time}")
            print(f"  - end_time: {span.end_time}")
            print(f"  - status: {span.status.name}")
            if span.tags:
                print(f"  - tags: {span.tags}")
            if span.logs:
                print(f"  - logs: {span.logs}")
            print("---")

    def shutdown(self) -> None:
        """No-op for the console exporter."""
        pass
