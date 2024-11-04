"""Web User Interface (UI) components for dttracer."""

import logging

logger = logging.getLogger(__name__)


class WebUI:
    """Manages the web UI for visualizing traces."""

    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self._server = None

    def start(self) -> None:
        """Start the web UI server."""
        # The actual server logic remains in web_server.py
        # This class acts as a placeholder to eventually manage
        # server state and lifecycle from the UI perspective.
        logger.info("Placeholder: Web UI starting on %s:%s.", self.host, self.port)
        print(f"Web UI Placeholder: Please run `dttracer serve` to start the web server.")
        print(f"Then, navigate to http://{self.host}:{self.port} in your browser.")

    def stop(self) -> None:
        """Stop the web UI server."""
        logger.info("Stopping web UI server.")
