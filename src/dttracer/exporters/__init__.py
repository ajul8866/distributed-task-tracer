from .base import BaseExporter
from .console import ConsoleExporter
from .performance import PerformanceExporter
from .api import APIExporter

# This is a conditional import to avoid hard dependencies for all users.
# The OTLPExporter class is only available if the required OpenTelemetry
# packages are installed. Users need to install them via e.g. `pip install dttracer[otel]`
try:
    from .otlp import OTLPExporter
    _OTLP_AVAILABLE = True
except ImportError:
    _OTLP_AVAILABLE = False
    OTLPExporter = None # type: ignore

__all__ = [
    'BaseExporter',
    'ConsoleExporter',
    'PerformanceExporter',
    'APIExporter',
    'OTLPExporter',
]
