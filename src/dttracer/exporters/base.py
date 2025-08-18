"""Base class for all exporters."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from ..span import Span
from ..settings import get_settings


class Exporter(ABC):
    """Abstract base class for exporting trace data."""

    def __init__(self, options: Optional[Dict[str, Any]] = None):
        """Initializes the Exporter.

        Args:
            options: A dictionary of exporter-specific options.
        """
        self.settings = get_settings()
        self.options = options or {}

    @abstractmethod
    def export(self, spans: list[Span]) -> None:
        """Exports a list of spans.

        This method must be implemented by subclasses to handle the
        actual transport or storage of the span data.

        Args:
            spans: A list of spans to export.
        """
        pass

    @classmethod
    @abstractmethod
    def get_name(cls) -> str:
        """Returns the unique name of the exporter."""
        pass
