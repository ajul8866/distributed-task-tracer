"""Terminal User Interface (TUI) for dttracer."""

import logging
from textual.app import App

logger = logging.getLogger(__name__)


class TUIApp(App):
    """The main TUI application for visualizing traces."""

    TITLE = "dttracer"
    SUB_TITLE = "Distributed Task Tracer"

    def on_mount(self) -> None:
        """Called when the app is mounted."""
        self.exit("TUI is not yet implemented.")

    def run_tui(self) -> None:
        """A convenience wrapper to run the TUI."""
        self.run()
