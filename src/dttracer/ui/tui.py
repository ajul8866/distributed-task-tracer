import rich
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, ScrollingContainer
from textual.screen import Screen
from textual.widgets import Footer, Header, Static, Placeholder, DataTable, ListView, ListItem, Label
from textual.reactive import reactive
from textual import events
from rich.style import Style
from rich.text import Text

from dttracer.span import Span
from dttracer.tracer import Tracer
from dttracer.ui.web import trace_to_dict


class TaskGraph(Placeholder):
    """A widget to display the task graph."""
    pass


class TraceDetails(ScrollingContainer):
    """A container to display details of the selected trace."""
    def compose(self) -> ComposeResult:
        yield Static("Select a trace to see details.", id="details-placeholder")
        yield Vertical(id="details-content")

    def update_details(self, span: Span) -> None:
        self.query_one("#details-content").remove_children()
        self.query_one("#details-placeholder").display = False

        # Display span information
        details = self.query_one("#details-content")
        details.mount(Label(f"Operation Name: [bold]{span.operation_name}[/bold]"))
        details.mount(Label(f"Service Name: [bold]{span.service_name}[/bold]"))
        details.mount(Label(f"Resource Name: [bold]{span.resource_name}[/bold]"))
        details.mount(Label(f"Start Time: {span.start_time}"))
        details.mount(Label(f"Duration: {span.duration_ms} ms"))

        # Display tags
        if span.tags:
            details.mount(Label("\nTags:"))
            table = DataTable()
            table.add_column("Key", width=20)
            table.add_column("Value", width=40)
            for key, value in span.tags.items():
                table.add_row(key, str(value))
            details.mount(table)

        # Display logs
        if span.logs:
            details.mount(Label("\nLogs:"))
            for log in span.logs:
                details.mount(Label(f"- {log.timestamp}: {log.message}"))

        # Display events (optional, can be more detailed)
        if span.events:
            details.mount(Label("\nEvents:"))
            for event in span.events:
                details.mount(Label(f"- {event.name} at {event.timestamp}"))

        # Display child spans
        if span.children:
            details.mount(Label("\nChild Spans:"))
            for child_span in span.children:
                details.mount(Label(f"- [italic]{child_span.operation_name}[/italic] ({child_span.duration_ms} ms)"))


class TraceList(ListView):
    """A list view to display trace summaries."""
    current_span: reactive[Span | None] = reactive(None)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Event handler for when a list item is selected."""
        # The item is a ListItem, the data is attached to its first child (Static)
        item = event.item
        if item and item.children:
            static_widget = item.children[0]
            if isinstance(static_widget, Static):
                span = getattr(static_widget, 'span', None)
                if span:
                    self.current_span = span


class TUI(Screen):
    """The main screen for the Tracer TUI."""

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("c", "clear", "Clear Traces"),
        Binding("d", "toggle_dark", "Toggle Dark Mode"),
    ]

    current_span: reactive[Span | None] = reactive(None)

    def compose(self) -> ComposeResult:
        """Create child widgets for the app."""
        yield Header()
        with Horizontal(id="main-container"):
            with Vertical(id="sidebar"):
                yield Static("Traces", id="trace-list-title")
                yield TraceList(id="trace-list")
            with Vertical(id="main-content"):
                yield TaskGraph(id="task-graph")
        with Vertical(id="details-container"):
            yield Static("Details", id="details-title")
            yield TraceDetails(id="trace-details")
        yield Footer()

    def on_mount(self) -> None:
        """Run when the screen is mounted."""
        self.load_traces()
        self.query_one("#trace-list").focus()

    def load_traces(self):
        """Load traces from the tracer and populate the list."""
        trace_list = self.query_one("#trace-list", TraceList)
        trace_list.clear()

        # In a real application, you would fetch these from your data store
        # For now, we'll create some dummy data
        tracer = Tracer()
        # Dummy trace generation for demonstration
        parent_span = tracer.start_span("main_script", tags={"script.name": "run_pipeline.py"})
        child_span1 = tracer.start_span("data_download", parent=parent_span, tags={"source": "api"})
        child_span2 = tracer.start_span("data_processing", parent=parent_span)
        child_span3 = tracer.start_span("model_training", parent=child_span2, tags={"algorithm": "linear_regression"})
        tracer.add_log(child_span3, "Training started")
        tracer.add_log(child_span3, "Training finished successfully")
        tracer.finish_span(child_span3)
        tracer.finish_span(child_span2)
        tracer.finish_span(child_span1)
        tracer.finish_span(parent_span)

        spans = tracer.get_spans()
        for span in spans:
            item_text = Text(f"{span.operation_name} ({span.service_name})")
            item_text.stylize(Style(color="cyan"))
            
            # Add duration info
            duration_str = f" - {span.duration_ms}ms" if span.duration_ms else ""
            item_text.append(Text(duration_str, style="dim"))

            static = Static(item_text)
            static.span = span # Attach the span object to the widget

            trace_list.append(ListItem(static))

    def watch_current_span(self, span: Span | None) -> None:
        """Called when the current_span reactive attribute changes."""
        details_view = self.query_one("#trace-details", TraceDetails)
        if span:
            details_view.update_details(span)
            # Also update the task graph
            self.update_task_graph(span)
        else:
            details_view.clear()

    def update_task_graph(self, span: Span):
        """Placeholder for updating the task graph visualization."""
        graph_widget = self.query_one("#task-graph", TaskGraph)
        # This is where you would render the graph based on the span
        # For now, we just display the name of the root operation
        graph_widget.placeholder = f"Graph for: {span.operation_name}"

    def action_clear(self) -> None:
        """An action to clear all traces."""
        trace_list = self.query_one("#trace-list", TraceList)
        trace_list.clear()
        self.query_one("#trace-details", TraceDetails).clear()
        self.query_one("#task-graph", TaskGraph).placeholder = "No trace selected"
        # In a real app, you would also clear the data source


class TracerApp(App):
    """The main TUI application."""
    CSS_PATH = "tui.tcss"
    SCREENS = {"main": TUI}

    def on_mount(self) -> None:
        self.push_screen("main")

if __name__ == "__main__":
    app = TracerApp()
    app.run()
