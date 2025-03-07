import logging
from .context import current_span


class DTTLogHandler(logging.Handler):
    """
    A logging handler that injects tracing information into log records.

    It adds the trace_id and span_id of the currently active span from the
    `dttracer.context` to the log record's `extra` dictionary. This allows
    downstream formatters or logging systems to correlate logs with specific
    spans in a distributed trace.
    """

    def emit(self, record):
        """Injects tracing info into the record and passes it to the next handler."""
        span = current_span()
        if span:
            # Use a prefix to avoid collisions with other attributes
            record.__dict__.update({
                'dttracer_trace_id': span.trace_id,
                'dttracer_span_id': span.span_id,
            })
        # The base Handler's emit method would normally format and handle the record,
        # but for an in-process handler like this, we modify the record in-place
        # and let the rest of the logging pipeline (e.g., other handlers) take over.
        # No super().emit(record) call is needed.


def get_logger(name):
    """
    Factory function to get a standard logger.

    While this function returns a standard logger, developers should ensure
    that an instance of `DTTLogHandler` is added to the logger's handlers
    to enable tracing correlation. This is typically done during application
    or library initialization.
    """
    return logging.getLogger(name)
