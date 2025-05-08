import os
from typing import Optional


class Settings:
    TRACE_ID_HEADER = "X-Trace-Id"
    DEFAULT_COLLECTOR_ENDPOINT = "http://localhost:4318"
    DEFAULT_EXPORT_INTERVAL = 5  # seconds

    def __init__(self) -> None:
        # Collector endpoint for OTLP/gRPC ingestion
        self.collector_endpoint: str = os.getenv(
            "DTT_COLLECTOR_ENDPOINT", self.DEFAULT_COLLECTOR_ENDPOINT
        )

        # How often to flush spans in seconds
        self.export_interval: int = int(os.getenv("DTT_EXPORT_INTERVAL", str(self.DEFAULT_EXPORT_INTERVAL)))

        # Path to a service-specific configuration file
        # Contains things like service name, environment, etc.
        self.service_config_path: Optional[str] = os.getenv("DTT_SERVICE_CONFIG_PATH")
        
        # Span sampling configuration
        self.sampler_type: str = os.getenv("DTT_SAMPLER_TYPE", "always_on")
        self.sampler_param: float = float(os.getenv("DTT_SAMPLER_PARAM", "1.0"))
