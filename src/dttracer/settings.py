"""Central configuration management for dttracer."""
import os
from functools import lru_cache
from typing import Any


class Settings:
    """Loads and stores configuration settings from environment variables."""

    def __init__(self):
        self.DEBUG: bool = os.getenv("DTTRACER_DEBUG", "false").lower() == "true"
        self.API_EXPORT_ENDPOINT: str = os.getenv(
            "DTTRACER_API_ENDPOINT", "https://api.dttracer.example.com/v1/traces"
        )
        self.LOG_FILE_PATH: str = os.getenv("DTTRACER_LOG_FILE", "/tmp/application.log")
        self._extra: dict[str, Any] = {}

    def get(self, key: str, default: Any | None = None) -> Any:
        """Get a configuration value by key."""
        return self._extra.get(key, default)

    def set(self, key: str, value: Any):
        """Set a configuration value by key."""
        self._extra[key] = value


@lru_cache(maxsize=None)
def get_settings() -> Settings:
    """Return a singleton instance of the settings."""
    return Settings()


# A global settings instance for easy access
settings = get_settings()
