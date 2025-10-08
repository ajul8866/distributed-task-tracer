from .exporters.base import BaseExporter
from .span import Span

class Collector:
    def __init__(self, exporter: BaseExporter):
        self.exporter = exporter

    def record_span(self, span: Span):
        if self.exporter:
            self.exporter.export(span)

    def shutdown(self):
        if self.exporter:
            self.exporter.shutdown()

