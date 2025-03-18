import os
import sys
from pathlib import Path
from typing import Optional, Dict, Any

# The environment variable prefix for this project
ENV_PREFIX = "DTTRACER_"

# --- Project Configuration ---
SERVICE_NAME = os.getenv(f"{ENV_PREFIX}SERVICE_NAME", "dttracer-cli")

# --- Collector Configuration ---
COLLECTOR_HOST = os.getenv(f"{ENV_PREFIX}COLLECTOR_HOST", "127.0.0.1")
COLLECTOR_PORT = int(os.getenv(f"{ENV_PREFIX}COLLECTOR_PORT", "4321"))
COLLECTOR_ADDRESS = f"{COLLECTOR_HOST}:{COLLECTOR_PORT}"

# --- Web UI Configuration ---
WEB_HOST = os.getenv(f"{ENV_PREFIX}WEB_HOST", "127.0.0.1")
WEB_PORT = int(os.getenv(f"{ENV_PREFIX}WEB_PORT", "8080"))

# --- Exporter Configuration ---
# Example: DTTRACER_OTLP_EXPORTER_ENDPOINT=http://localhost:4317
OTLP_EXPORTER_ENDPOINT = os.getenv(f"{ENV_PREFIX}OTLP_EXPORTER_ENDPOINT")
OTLP_EXPORTER_HEADERS = _parse_headers(os.getenv(f"{ENV_PREFIX}OTLP_EXPORTER_HEADERS"))

# --- Context Propagation ---
# Header name for trace context propagation over HTTP
TRACE_CONTEXT_HEADER_NAME = "x-dttracer-trace-context"

# --- Logging ---
# Log level can be set via env var or CLI flag.
# Defaults to WARNING if not set.
LOG_LEVEL = os.getenv(f"{ENV_PREFIX}LOG_LEVEL", "WARNING").upper()


def _parse_headers(header_string: Optional[str]) -> Optional[Dict[str, str]]:
    """Parses a comma-separated header string into a dictionary."""
    if not header_string:
        return None
    headers = {}
    try:
        for header in header_string.split(","):
            key, value = header.strip().split("=", 1)
            headers[key] = value
        return headers
    except ValueError:
        # If parsing fails, return None to let the exporter handle it
        return None
