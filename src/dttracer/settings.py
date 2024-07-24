"""Configuration settings for dttracer."""

import os
from pathlib import Path
from typing import Optional

try:
    import tomllib  # type: ignore
except ImportError:
    # Python < 3.11
    import tomli as tomllib  # type: ignore

# Default configuration values
DEFAULT_ENDPOINT = "local"
DEFAULT_LOCAL_PATH = "dttracer_trace.log"
DEFAULT_LOG_TRACER = True
DEFAULT_CONFIG_PATH = "pyproject.toml"


class Settings:
    """Loads and provides access to configuration settings."""

    def __init__(self) -> None:
        # Initialize with default values
        self.endpoint: str = DEFAULT_ENDPOINT
        self.local_path: str = DEFAULT_LOCAL_PATH
        self.log_tracer: bool = DEFAULT_LOG_TRACER

        self._load_from_file(DEFAULT_CONFIG_PATH)
        self._load_from_env()

    def _load_from_file(self, path: str) -> None:
        """Load configuration from a TOML file."""
        config_path = Path(path)
        if not config_path.is_file():
            # Config file not found, proceed with defaults
            return

        try:
            with open(config_path, "rb") as f:
                data = tomllib.load(f)
        except tomllib.TOMLDecodeError:
            # Invalid TOML, proceed with defaults
            return

        tracer_config = data.get("tool", {}).get("dttracer", {})
        self.endpoint = tracer_config.get("endpoint", self.endpoint)
        self.local_path = tracer_config.get("local_path", self.local_path)
        self.log_tracer = tracer_config.get("log_tracer", self.log_tracer)

    def _load_from_env(self) -> None:
        """Override configuration with environment variables."""
        if "DTT_ENDPOINT" in os.environ:
            self.endpoint = os.environ["DTT_ENDPOINT"]
        if "DTT_LOCAL_PATH" in os.environ:
            self.local_path = os.environ["DTT_LOCAL_PATH"]
        if "DTT_LOG_TRACER" in os.environ:
            self.log_tracer = os.environ["DTT_LOG_TRACER"].lower() in ("true", "1", "t")

    def get_output_path(self) -> Optional[Path]:
        """Gets the path where trace data should be written, if applicable."""
        if self.endpoint == "local":
            return Path(self.local_path)
        return None


# A singleton instance of settings for easy access
settings = Settings()
