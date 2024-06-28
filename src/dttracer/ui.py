"""UI components for dttracer."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any


class BaseUI(ABC):
    """Abstract base class for user interfaces."""

    def __init__(self, tracer_client):
        """Initializes the UI with a connection to the tracing data.

        Args:
            tracer_client: An object with a method `get_all_events()`
                           to fetch tracing data.
        """
        self.client = tracer_client
        self._events: List[Dict[str, Any]] = []

    def load_data(self):
        """Fetches and stores the latest tracing data."""
        self._events = self.client.get_all_events()

    @abstractmethod
    def run(self):
        """Starts the user interface."""
        pass


class TUI(BaseUI):
    """Terminal User Interface for visualizing traces."""

    def run(self):
        """Runs the TUI."""
        print("--- dttracer TUI ---")
        print(f"Loaded {len(self._events)} trace events.")
        print("(Placeholder for TUI implementation)")
        # TODO: Implement TUI logic using a library like 'rich' or 'textual'.
        # - Display a list of spans.
        # - Allow selection to view details, logs, and child spans.
        # - Show a timeline view.
        # - Animate trace updates in real-time.
