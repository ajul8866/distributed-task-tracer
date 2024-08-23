"""Configuration settings for dttracer."""

import os
from pathlib import Path

# --- Path Configuration ---
# The root directory of the user's project, where .dttracer/ will be created.
# Defaults to the current working directory when the tracer is initialized.
PROJECT_ROOT = Path.cwd()

# The directory where dttracer will store its data.
DTTRACER_DIR = PROJECT_ROOT / ".dttracer"

# --- Server Configuration ---
# Host and port for the central collector UI.
# Can be overridden by environment variables.
UI_HOST = os.environ.get("DTTRACER_UI_HOST", "127.0.0.1")
UI_PORT = int(os.environ.get("DTTRACER_UI_PORT", "8080"))

# --- Tracing Configuration ---
# The sampling rate for traces (0.0 to 1.0).
# A value of 1.0 means all traces are recorded.
SAMPLING_RATE = float(os.environ.get("DTTRACER_SAMPLING_RATE", "1.0"))

# --- Logging Configuration ---
# Log level for the dttracer library.
LOG_LEVEL = os.environ.get("DTTRACER_LOG_LEVEL", "INFO").upper()

# Ensure the .dttracer directory exists
def ensure_dttracer_dir():
    DTTRACER_DIR.mkdir(parents=True, exist_ok=True)
