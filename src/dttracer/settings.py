"""Global configuration settings for the distributed-task-tracer."""

import os
from pathlib import Path
from typing import Optional

# Default path to the configuration file
DEFAULT_CONFIG_PATH: Path = Path.home() / ".config" / "dttracer" / "config.yaml"

# Environment variable to override the default config path
CONFIG_PATH_ENV_VAR: str = "DTTRACER_CONFIG_PATH"


def get_config_path() -> Optional[Path]:
    """Retrieves the path to the configuration file.

    The path is determined in the following order:
    1. The value of the `DTTRACER_CONFIG_PATH` environment variable.
    2. The default path (`~/.config/dttracer/config.yaml`).

    Returns:
        The path to the configuration file, or None if the file does not exist.
    """
    config_path_str = os.getenv(CONFIG_PATH_ENV_VAR)
    if config_path_str:
        return Path(config_path_str)
    if DEFAULT_CONFIG_PATH.exists():
        return DEFAULT_CONFIG_PATH
    return None
