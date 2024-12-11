"""Distributed Task Tracer (dttracer)

A toolkit for tracing distributed, CLI-based task pipelines.
"""

import os

from dttracer.span import Span, SpanKind
from dttracer.tracer import Tracer
from dttracer.transport import NoOpTransport, HttpTransport

# A package-level, singleton tracer instance.
# This is initialized as a no-op tracer by default.
_tracer: Tracer = Tracer(transport=NoOpTransport())


def get_tracer() -> Tracer:
    """Returns the configured tracer instance."""
    global _tracer
    return _tracer


def _configure_tracer():
    """Initializes or reconfigures the singleton tracer instance based on env vars.

    This function is called at import time to set up the tracer. If the
    environment is already set up (e.g., by a parent process), this function
    will re-establish the context in the current child process.
    """
    global _tracer
    
    # Check for the environment variable set by the dttracer CLI proxy
    collector_endpoint = os.environ.get('DTTRACER_COLLECTOR_ENDPOINT')
    if collector_endpoint:
        # We are running within a traced context.
        # Initialize the tracer with the appropriate transport.
        transport = HttpTransport(collector_endpoint)
        _tracer = Tracer(transport=transport)
        # Re-establish the context for the current process if the header is present.
        _tracer.reestablish_context()
    else:
        # No tracing context, ensure we have a no-op tracer.
        _tracer = Tracer(transport=NoOpTransport())

# Configure the tracer instance when the package is first imported.
_configure_tracer()

__version__ = "0.1.0"
__all__ = ['get_tracer', 'Span', 'SpanKind']
