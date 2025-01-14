import argparse
import dttracer.ui.tui as tui
from dttracer import __version__

def run():
    parser = argparse.ArgumentParser(
        prog="dttracer", description="Distributed Task Tracer CLI"
    )
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    tui_parser = subparsers.add_parser("tui", help="Launch Terminal UI")
    tui_parser.set_defaults(func=lambda args: tui.TuiApp().run())
    args = parser.parse_args()
    if hasattr(args, "func"):
        args.func(args)
