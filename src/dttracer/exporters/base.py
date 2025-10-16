"""Base exporter functionality."""

import abc
from typing import Any, Dict, List

from dttracer.span import Span


class BaseExporter(abc.ABC):
    """Base exporter for spans."""

    @abc.abstractmethod
    def export(self, spans: List[Span]) -> None:
        """Export a list of spans.

        Args:
            spans: The spans to export.
        """
        pass

    def export_dict(self, span_dict: Dict[str, Any]) -> None:
        """Export a span dictionary.

        Args:
            span_dict: The span dictionary to export.
        """
        # Default implementation does nothing
        pass

    def close(self) -> None:
        """Close the exporter and flush any pending data."""
        # Default implementation does nothing
        pass

    @property
    @abc.abstractmethod
    def name(self) -> str:
        """Get the name of the exporter."""
        pass
