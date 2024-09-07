"""Global configuration and settings for dttracer."""

import os
from typing import Optional


class Settings:
    """Holds configuration settings for the tracer and UI."""

    def __init__(self):
        # Collector settings
        self.collector_endpoint: str = os.getenv("DTTRACER_COLLECTOR_ENDPOINT", "http://localhost:8000/ingest")
        self.collector_host: str = os.getenv("DTTRACER_COLLECTOR_HOST", "localhost")
        self.collector_udp_port: int = int(os.getenv("DTTRACER_COLLECTOR_UDP_PORT", "9000"))
        
        # Transport settings
        self.transport_type: str = os.getenv("DTTRACER_TRANSPORT", "http")

        # UI settings
        self.web_ui_host: str = os.getenv("DTTRACER_WEB_HOST", "0.0.0.0")
        self.web_ui_port: int = int(os.getenv("DTTRACER_WEB_PORT", "8080"))


# A global settings instance, initialized on first import.
_settings: Optional[Settings] = None

def get_settings() -> Settings:
    """Returns the singleton settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
