"""
Console exporter for debugging and development.

This exporter simply prints the serialized spans to the console.
It's useful for quick verification and debugging.
"""

import json
from typing import List
from .base import Exporter
from ..span import Span


class ConsoleExporter(Exporter):
    """Exports spans by printing them to the console."""

    def export(self, spans: List[Span]) -> None:
        """Prints the span data to standard output."""
        for span in spans:
            print("--- Span ---")
            print(json.dumps(span.to_dict(), indent=2))
            print("------------")
