"""CLI entrypoint for dttracer.

This module provides the main command-line interface for the dttracer tool.
It supports running a command under tracing, starting the collector/UI,
and other utility functions.
"""
import argparse
import logging
import os
import subprocess
import sys
from typing import List, Optional

from . import __version__
from .collector import run_collector
from .settings import DEFAULT_UI_HOST, DEFAULT_UI_PORT

log = logging.getLogger(__name__)


def parse_args(args: Optional[List[str]] = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="dttracer",
        description="A distributed tracing and debugging toolkit for CLI-based task pipelines.",
    )
    parser.add_argument(
        "-v", "--version", action="version", version=f"%(prog)s {__version__}"
    )

    subparsers = parser.add_subparsers(dest="command", help="Sub-commands")

    # `run` command
    run_parser = subparsers.add_parser(
        "run", help="Run a command under tracing"
    )
    run_parser.add_argument(
        "command",
        nargs=argparse.REMAINDER,
        help="The command to execute and trace.",
    )
    run_parser.add_argument(
        "--service-name",
        default="cli_task",
        help="The name of the service for this trace.",
    )

    # `ui` command
    ui_parser = subparsers.add_parser(
        "ui", help="Start the collector and web UI for tracing data"
    )
    ui_parser.add_argument(
        "--host",
        default=DEFAULT_UI_HOST,
        help=f"Host for the web UI. Defaults to {DEFAULT_UI_HOST}.",
    )
    ui_parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_UI_PORT,
        help=f"Port for the web UI. Defaults to {DEFAULT_UI_PORT}.",
    )
    ui_parser.add_argument(
        "--tui",
        action="store_true",
        help="Launch the Terminal UI (TUI) instead of the web UI.",
    )
    ui_parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not automatically open the web UI in a browser.",
    )

    # `export` command
    export_parser = subparsers.add_parser(
        "export", help="Export traces from a file to a supported backend."
    )
    export_parser.add_argument("filepath", help="Path to the trace file (e.g., trace.json).")
    export_parser.add_argument(
        "--format",
        choices=["console", "performance", "api"],
        default="console",
        help="The export format to use. Defaults to 'console'.",
    )
    export_parser.add_argument(
        "--target",
        help="The target for the export (e.g., API endpoint).",
    )

    return parser.parse_args(args)


def handle_ui_command(args: argparse.Namespace) -> None:
    """Handle the `ui` subcommand."""
    if args.tui:
        try:
            from .ui.tui import run_tui

            run_tui()
            return
        except ImportError as e:
            log.error(
                "Failed to import TUI dependencies. Please install them: `pip install dttracer[tui]`"
            )
            log.debug(e, exc_info=True)
            sys.exit(1)
        except Exception as e:
            # Catch other potential errors, like TUI not being able to run in the current environment
            log.error("Could not start the TUI: %s", e)
            log.debug(e, exc_info=True)
            log.info("Falling back to the web UI...")
            # Fall through to start the web server if TUI fails

    # Default to web UI
    log.info("Starting collector and web UI on http://%s:%d", args.host, args.port)
    try:
        run_collector(host=args.host, port=args.port, open_browser=not args.no_browser)
    except Exception:
        log.exception("Failed to start collector and web UI")
        sys.exit(1)


def handle_export_command(args: argparse.Namespace) -> None:
    """Handle the `export` subcommand."""
    from .exporters import get_exporter

    exporter = get_exporter(args.format)
    exporter.export(args.filepath, target=args.target)


def main() -> None:
    """Main entrypoint for the CLI."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    args = parse_args()

    if args.command == "run":
        if not args.command:
            log.error("The `run` command requires a command to execute.")
            sys.exit(1)
        log.info("Executing command under tracing: %s", " ".join(args.command))
        # The tracing logic is injected via a CLI proxy, not implemented here.
        # This is a placeholder for a real implementation.
        # A real implementation would likely use `subprocess.run` with modified `env`.
        try:
            # Example: subprocess.run(args.command, check=True)
            # For now, we just print what would be traced.
            print(f"[DTTracer placeholder] Would trace: {args.command}")
        except Exception:
            log.exception("Command execution failed")
            sys.exit(1)

    elif args.command == "ui":
        handle_ui_command(args)

    elif args.command == "export":
        handle_export_command(args)

    else:
        # If no subcommand is given, print help and exit
        parse_args(["--help"])


if __name__ == "__main__":
    main()
