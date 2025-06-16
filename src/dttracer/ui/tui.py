# Copyright 2023 The Distributed-Task-Tracer Authors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Terminal User Interface (TUI) for the Tracer."""

from __future__ import annotations

import datetime
from typing import Any, Optional

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical
from textual.reactive import reactive
from textual.screen import ModalScreen
from textual.widgets import DataTable, Footer, Header, Pretty, Static

from ..collector import Collector
from ..span import Span


class SpanDetailScreen(ModalScreen):
    """A modal screen to show details of a single span."""

    BINDINGS = [("escape", "dismiss", "Close")]

    def __init__(self, span: Span, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.span = span

    def compose(self) -> ComposeResult:
        yield Container(
            Static(f"Details for Span: {self.span.span_id}", classes="detail-title"),
            Pretty(self.span),
            classes="detail-dialog",
        )

    def on_mount(self) -> None:
        self.query_one(".detail-dialog").border_title = "Span Details"


class TracerTui(App):
    """The main TUI application."""

    CSS_PATH = "tui.tcss"
    TITLE = "Distributed Task Tracer - TUI"

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("c", "clear", "Clear"),
        Binding("r", "refresh", "Refresh"),
        Binding("d", "toggle_dark", "Toggle Dark Mode"),
        Binding("f", "toggle_follow", "Toggle Follow"),
    ]

    span_data: reactive[list[Span]] = reactive([], init=False)
    follow_mode: reactive[bool] = reactive(True, init=False)

    def __init__(self, collector: Collector, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.collector = collector

    def compose(self) -> ComposeResult:
        """Create child widgets for the app."""
        yield Header()
        with Container(id="main-container"):
            with Vertical(id="table-container"):
                yield DataTable(id="spans-table", cursor_type="row")
            with Vertical(id="details-container"):
                yield Static("Select a span to see details.", id="details-pane")
        yield Footer()

    def on_mount(self) -> None:
        """Called when app is mounted."""
        table = self.query_one(DataTable)
        table.add_columns("Timestamp", "Trace ID", "Span ID", "Parent", "Operation", "Status", "Duration (ms)")
        table.cursor_type = "row"
        self.set_interval(1.0, self.refresh_spans)
        # initial population
        self.refresh_spans()

    @work(exclusive=True, thread=True)
    def refresh_spans(self) -> None:
        """Fetches new spans from the collector and updates the UI."""
        new_spans = self.collector.get_all_spans()
        # Use call_from_thread to safely update the UI from a worker thread.
        self.call_from_thread(self._update_table, new_spans)

    def _update_table(self, spans: list[Span]) -> None:
        """Updates the table with the provided list of spans."""
        # Keep track of old IDs to efficiently clear and update
        old_span_ids = {row[1] for row in self.query_one(DataTable).rows}
        new_span_ids = {span.span_id for span in spans}
        
        if old_span_ids == new_span_ids:
            return # No changes, do nothing

        table = self.query_one(DataTable)
        table.clear()

        sorted_spans = sorted(spans, key=lambda s: s.start_time, reverse=True)

        for span in sorted_spans:
            duration_ms = 0
            if span.end_time:
                duration_ms = (span.end_time - span.start_time).total_seconds() * 1000

            status = "OK"
            if span.status.is_error:
                status = "ERROR"
            elif span.status.is_ok:
                status = "OK"
            else:
                status = "UNKNOWN"

            table.add_row(
                span.start_time.strftime("%H:%M:%S"),
                span.trace_id[-8:],
                span.span_id[-8:],
                span.parent_span_id[-8:] if span.parent_span_id else "(root)",
                span.operation_name,
                status,
                f"{duration_ms:.2f}",
                key=span.span_id,
            )
        
        self.span_data = spans
        if self.follow_mode and table.row_count > 0:
            table.move_cursor(row=0)
            table.scroll_home(animate=False)

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        """Event handler for when a row is highlighted."""
        span_id = event.row_key.value if event.row_key else None
        if span_id:
            span = next((s for s in self.span_data if s.span_id == span_id), None)
            if span:
                details_pane = self.query_one("#details-pane", Static)
                details_pane.update(self._format_span_details(span))

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Event handler for when a row is selected."""
        span_id = event.row_key.value if event.row_key else None
        if span_id:
            span = next((s for s in self.span_data if s.span_id == span_id), None)
            if span:
                self.push_screen(SpanDetailScreen(span))

    def _format_span_details(self, span: Span) -> str:
        """Formats a span object for display in the details pane."""
        duration_ms = 0
        if span.end_time:
            duration_ms = (span.end_time - span.start_time).total_seconds() * 1000

        parent_id = span.parent_span_id[-8:] if span.parent_span_id else "(root)"
        details = (
            f"[b]Span ID:[/b] {span.span_id}\n"
            f"[b]Trace ID:[/b] {span.trace_id}\n"
            f"[b]Parent ID:[/b] {parent_id}\n"
            f"[b]Operation:[/b] {span.operation_name}\n"
            f"[b]Start Time:[/b] {span.start_time.isoformat()}\n"
            f"[b]End Time:[/b] {span.end_time.isoformat() if span.end_time else 'N/A'}\n"
            f"[b]Duration (ms):[/b] {duration_ms:.2f}\n"
            f"[b]Status:[/b] {span.status.name} ({span.status.description})\n"
            f"[b]Service Name:[/b] {span.service_name}\n"
            f"[b]Resource:[/b] {span.resource_name}\n"
        )
        if span.events:
            details += f"\n[b]Events ({len(span.events)}):[/b]\n"
            for event in span.events:
                details += f"  - {event.name} @ {event.timestamp.isoformat()}\n"
        return details

    def action_clear(self) -> None:
        """Action to clear the collected data."""
        self.collector.clear_spans()
        self.query_one(DataTable).clear()
        self.query_one("#details-pane", Static).update("No spans selected.")

    def action_refresh(self) -> None:
        """Action to manually refresh the span data."""
        self.refresh_spans()

    def action_toggle_follow(self) -> None:
        """Toggles follow mode."""
        self.follow_mode = not self.follow_mode
        self.notify(f"Follow mode: {'ON' if self.follow_mode else 'OFF'}")


if __name__ == "__main__":
    # This is for basic testing and doesn't connect to a real collector.
    class MockCollector:
        def __init__(self) -> None:
            self.spans = [
                Span(
                    span_id="s1",
                    trace_id="t1",
                    operation_name="main",
                    start_time=datetime.datetime.now() - datetime.timedelta(seconds=10),
                    end_time=datetime.datetime.now() - datetime.timedelta(seconds=5),
                ),
                Span(
                    span_id="s2",
                    trace_id="t1",
                    parent_span_id="s1",
                    operation_name="fetch_data",
                    start_time=datetime.datetime.now() - datetime.timedelta(seconds=9),
                    end_time=datetime.datetime.now() - datetime.timedelta(seconds=6),
                ),
            ]

        def get_all_spans(self) -> list[Span]:
            return self.spans

        def clear_spans(self) -> None:
            self.spans = []

    app = TracerTui(MockCollector())
    app.run()
