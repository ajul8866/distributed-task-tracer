"""Text-based UI for visualizing traces."""

import textual.app
import textual.widgets
import textual.reactive
from textual.containers import Vertical, Horizontal

from ..span import Span


class SpanDetails(textual.widgets.Static):
    """A widget to display the details of a single span."""

    def render_span(self, span: Span):
        """Renders the provided span's details."""
        # Tags can be missing, so we get an empty dict if they are not present.
        tags = span.tags if span.tags is not None else {}
        
        details = (
            f"Trace ID: {span.trace_id}\n"
            f"Span ID: {span.span_id}\n"
            f"Parent Span ID: {span.parent_span_id}\n"
            f"Operation Name: {span.operation_name}\n"
            f"Start Time: {span.start_time}\n"
            f"End Time: {span.end_time}\n"
            f"Duration: {(span.end_time - span.start_time):.4f}s\n"
            f"Status: {span.status.name}\n"
            f"\nTags:\n"
        )
        for key, value in tags.items():
            details += f"  {key}: {value}\n"

        self.update(details)


class SpanList(textual.widgets.ListView):
    """A widget to display a list of spans."""

    def populate(self, spans: list[Span]):
        """Populates the list with a list of spans."""
        self.clear()
        for span in spans:
            self.append(textual.widgets ListItem(textual.widgets.Label(f"{span.operation_name} ({span.duration_ms:.2f}ms)")))


class TUIApp(textual.app.App):
    """The main TUI application."""

    CSS_PATH = "tui.tcss"
    TITLE = "dttracer TUI"

    def compose(self):
        """Compose the UI."""
        yield Horizontal(
            SpanList(id="span-list"),
            SpanDetails(id="span-details"),
        )

    def on_mount(self):
        """Called when the app is mounted."""
        self.query_one(SpanList).focus()

    def on_list_view_selected(self, event: ListView.Selected):
        """Called when a span is selected from the list."""
        span = event.item.span
        self.query_one(SpanDetails).render_span(span)


if __name__ == "__main__":
    app = TUIApp()
    app.run()
