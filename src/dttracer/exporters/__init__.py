"""Exporters for sending trace data to various backends."""

from .base import Exporter
from .console import ConsoleExporter
from .performance import PerformanceExporter

try:
    from .api import APIExporter
except ImportError:
    APIExporter = None  # type: ignore

try:
    from .otlp import OTLPExporter
except ImportError:
    # The OTLP exporter's own __init__ will raise a more helpful error if the
    # optional dependencies are installed but the underlying opentelemetry
    # library is missing. This check handles the case where the [otlp] extra
    # is not installed at all.
    OTLPExporter = None  # type: ignore

__all__ = [
    "Exporter",
    "ConsoleExporter",
    "APIExporter",
    "PerformanceExporter",
    "OTLPExporter",
]
