import textual.app
import textual.widgets


class TuiApp(textual.app.App):
    """A Terminal UI for visualizing task traces."""

    CSS_PATH = "tui.tcss"

    def on_mount(self) -> None:
        """Actions to perform when the app is first mounted."""
        self.title = "dttracer TUI"
        # Initialize the main content grid
        self.query_one("#main-grid").focus()

    def compose(self):
        """Create the initial layout of the TUI."""
        yield textual.widgets.Header(show_clock=True)
        with textual.widgets.Vertical(id="main-grid"):
            yield textual.widgets.Footer()

    def key_q(self):
        """Exit the application when 'q' is pressed."""
        self.exit()
