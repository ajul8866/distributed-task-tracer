"""Textual TUI for displaying trace data."""

import rich.table
from textual import events
from textual.app import App
from textual.reactive import Reactive
from textual.widgets import Footer, Header, Placeholder, Static

from dttracer import settings
from dttracer.collector import Collector


class TraceTUI(App):
    """A Terminal UI to visualize task graphs, timelines, and logs."""

    show_trace_id: Reactive[str] = Reactive("")

    async def on_load(self, event: events.Load) -> None:
        """Bind keys."""
        await self.bind("q", "quit", "Quit")

    def watch_show_trace_id(self, trace_id: str) -> None:
        """Called when show_trace_id changes."""
        # This is a placeholder for future functionality to display a specific trace.
        pass

    def _get_traces(self):
        """Fetches traces from the collector."""
        collector = Collector()
        return collector.get_traces()

    def render_traces(self):
        """Renders the main trace table."""
        traces = self._get_traces()
        
        # Check if traces is None or empty before proceeding
        if not traces:
            self.query_one("#traces_container").update(Static("No traces found to display."))
            return

        table = rich.table.Table("Trace ID", "Status", "Spans", "Duration (ms)")
        for trace_id, trace_data in traces.items():
            spans = trace_data.get("spans", [])
            # Calculate duration from span timestamps
            duration = max([s.get("end_time", 0) for s in spans]) - min([s.get("start_time", 0) for s in spans]) if spans else 0
            status = "OK" if all(s.get("status", "error") == "ok" for s in spans) else "Error"
            table.add_row(trace_id, status, str(len(spans)), f"{duration:.2f}")
        
        self.query_one("#traces_container").update(Static(table))


    async def on_mount(self, event: events.Mount) -> None:
        """Create the grid layout."""
        self.body.height = None  # type: ignore
        await self.view.dock(Header(), edge="top")
        await self.view.dock(Footer(), edge="bottom")

        # A container to hold the trace list.
        await self.view.dock(Placeholder(id="traces_container"), edge="top")
        
        # Initial render
        self.set_interval(2.0, self.render_traces)
        self.render_traces()


def run():
    """Entry point for running the TUI."""
    TraceTUI.run(log=settings.get("log_path"), title="DTTracer TUI")
