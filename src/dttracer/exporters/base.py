"""
Base class for trace exporters.

Exporters are responsible for sending finished spans to a backend
for storage, analysis, and visualization. This module defines the
abstract interface that all exporters must implement.
"""

from abc import ABC, abstractmethod
from typing import List
from ..span import Span


class Exporter(ABC):
    """Abstract base class for all span exporters."""

    @abstractmethod
    def export(self, spans: List[Span]) -> None:
        """
        Exports a batch of spans.

        Args:
            spans: A list of finished spans to be exported.
        """
        pass
