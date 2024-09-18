"""Defines the base class for all exporters."""
from abc import ABC, abstractmethod
from typing import List

from dttracer.span import Span


class Exporter(ABC):
    """Abstract base class for exporting span data."""

    @abstractmethod
    def export(self, spans: List[Span]) -> None:
        """Exports a list of finished spans.

        Args:
            spans: A list of finished Span objects to be exported.
        """
        pass

    @abstractmethod
    def shutdown(self) -> None:
        """Shuts down the exporter.
        
        This method is called when the tracer is being shut down and
        provides an opportunity to flush any buffered data and close
        connections.
        """
        pass
