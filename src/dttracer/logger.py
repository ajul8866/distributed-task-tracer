"""Logger configuration for dttracer.

Provides a central logger instance with consistent formatting.
"""

import logging
import sys

# Define a custom formatter for better readability
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Create a formatter instance
_formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)


def get_logger(name: str) -> logging.Logger:
    """Configures and returns a logger instance.

    Ensures that repeated calls with the same name return the same
    configured logger, preventing duplicate handlers.

    Args:
        name: The name for the logger, typically __name__.

    Returns:
        A configured logging.Logger instance.
    """
    logger = logging.getLogger(name)

    # If the logger already has handlers, it's already configured.
    if logger.handlers:
        return logger

    # Set the logging level from the environment or default to INFO.
    log_level = logging.INFO
    if logging.getLevelName("DEBUG") == "DEBUG":
        # We are in a development environment, check for debug mode
        import os
        if os.getenv("DTTRACER_DEBUG"):
            log_level = logging.DEBUG

    logger.setLevel(log_level)

    # Create a stream handler to write to stdout
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setLevel(log_level)

    # Set the formatter for the handler
    stream_handler.setFormatter(_formatter)

    # Add the handler to the logger
    logger.addHandler(stream_handler)

    # Prevent log messages from propagating to the root logger
    logger.propagate = False

    return logger
