"""Command-Line Interface for dttracer."""

import argparse
import os
import subprocess
import sys
import json
from . import __version__, get_tracer


def _handle_context(context_str):
    """Parses and sets the context from a JSON string environment variable."""
    if not context_str:
        return
    try:
        context = json.loads(context_str)
        tracer = get_tracer()
        # Assuming tracer.set_context can handle a dictionary.
        tracer.set_context(context)
    except json.JSONDecodeError:
        print(f"DTTracer Warning: Could not decode DTTRACER_CONTEXT: '{context_str}'", file=sys.stderr)


def run():
    """Main entry point for the CLI proxy."""
    parser = argparse.ArgumentParser(
        prog="dttracer",
        description="Instrument and trace a command-line task.",
        add_help=False  # Let the proxied command handle its own help
    )
    # A custom argument to distinguish dttracer args from the target command's args
    parser.add_argument("cmd", nargs="...", help="The command to trace.")

    # We parse known args to prevent dttracer from crashing on the target command's args
    if "dttracer" in sys.argv[0]:
        # We are in the `dttracer run <command>` mode
        args, unknown_args = parser.parse_known_args()
        if not args.cmd:
            parser.print_help()
            sys.exit(1)

        # Handle context propagation for distributed tracing
        context_str = os.environ.get("DTTRACER_CONTEXT")
        _handle_context(context_str)

        # Start tracing the command
        tracer = get_tracer()
        with tracer.start_span(command=" ".join(args.cmd)):
            # Execute the user's command and replace the current process
            try:
                # The user's command might include arguments, which `args.cmd` captures
                # as a list. subprocess.run will handle this correctly.
                # We use sys.executable to run the target command in case it's a Python script.
                # If it's an executable, `args.cmd` will start with its name.
                completed_process = subprocess.run(args.cmd)
                sys.exit(completed_process.returncode)
            except FileNotFoundError:
                print(f"DTTracer Error: Command not found: '{args.cmd[0]}'", file=sys.stderr)
                sys.exit(127)


def main():
    """Primary CLI entry point, handling different modes like 'run' or 'tui'."""
    parser = argparse.ArgumentParser(
        prog="dttracer",
        description="Distributed Task Tracer CLI"
    )
    parser.add_argument("-v", "--version", action="version", version=f"dttracer {__version__}")
    subparsers = parser.add_subparsers(dest="command", help="Sub-commands")

    # `run` subcommand for instrumenting another process
    parser_run = subparsers.add_parser("run", help="Run a command with tracing enabled.")
    parser_run.add_argument("command_args", nargs=argparse.REMAINDER, help="Command and its arguments to execute.")

    # `tui` subcommand to launch the terminal UI
    subparsers.add_parser("tui", help="Launch the terminal UI.")

    # `web` subcommand to launch the web UI
    subparsers.add_parser("web", help="Launch the web UI.")

    # If no command is given, print help.
    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(1)

    args = parser.parse_args()

    if args.command == "run":
        if not args.command_args:
            print("DTTracer Error: No command provided to 'run'.", file=sys.stderr)
            sys.exit(1)
        os.environ["DTTRACER_MODE"] = "run"
        os.environ["DTTRACER_TARGET"] = " ".join(args.command_args)
        # The `run` function handles execution. We re-execute to simplify argument parsing
        # between dttracer and the target command.
        # This replaces the current process with `python -m dttracer -- <command>`
        # but with a clear separation of concerns.
        # The `run()` function will now be the effective entry point.
        # We can simplify this by directly calling run.
        # To maintain clarity, we replace sys.argv to simulate the `dttracer <command>` call.
        sys.argv = ["dttracer"] + args.command_args
        run()
    elif args.command == "tui":
        from .ui.tui import main as tui_main
        tui_main()
    elif args.command == "web":
        from .web_server import main as web_main
        web_main()
    else:
        parser.print_help()
        sys.exit(1)
