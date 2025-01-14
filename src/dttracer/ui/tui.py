import urwid
from dttracer import collector

class TuiApp:
    def __init__(self):
        self.collector = collector.get_collector()
        self.span_list = self._build_span_list()
        self.main_loop = urwid.MainLoop(
            urwid.Frame(
                urwid.Padding(self.span_list, left=2, right=2),
                header=urwid.Text("DTTracer Terminal UI (q to quit)"),
            ),
            unhandled_input=self.handle_input,
        )

    def _build_span_list(self):
        items = []
        for span in self.collector.iter_spans():
            txt = f"{span.trace_id}: {span.operation_name} [{span.duration:.2f}ms]"
            items.append(urwid.Text(txt))
        return urwid.ListBox(urwid.SimpleListWalker(items))

    def handle_input(self, key):
        if key in ("q", "Q"):
            raise urwid.ExitMainLoop()

    def run(self):
        self.main_loop.run()
