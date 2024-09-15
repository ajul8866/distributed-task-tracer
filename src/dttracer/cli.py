"""Command-line interface for the dttracer proxy."""

import argparse
import os
import sys

from .tracer import Tracer, trace_span
from .context import Context
from .transport import Transport


def main():
    """Main entry point for the dttracer CLI."""
    parser = argparse.ArgumentParser(
        prog="dttracer", description="Distributed tracing proxy for CLI tasks"
    )
    parser.add_argument(
        "command",
        nargs=argparse.REMAINDER,
        help="The command and its arguments to execute and trace.",
    )
    # Add arguments for setting trace parent, service name, etc.
    # Example: parser.add_argument('--parent', help='Parent trace ID')
    # ... (add more as needed)
    
    args = parser.parse_args()

    if not args.command:
        parser.error("No command provided to trace.")

    # Initialize context, potentially from environment variables or CLI args
    # This is where distributed context propagation would happen.
    # For now, we'll create a new trace.
    ctx = Context()
    
    # Initialize transport to send data to the collector
    # This could be configured via settings.
    transport = Transport()
    
    # Initialize the main tracer instance
    tracer = Tracer(transport=transport, context=ctx)

    # Use a high-level span to trace the entire command execution
    command_str = " ".join(args.command)
    with trace_span(
        tracer,
        "cli_execution",
        {"command": command_str, "user": os.getenv("USER")},
    ):
        # Replace the current process with the target command.
        # The `os.execvp` family of functions replaces the current process image
        # with a new one, allowing the command to run as if it was invoked directly.
        # The tracer's context (thread-local storage) will be inherited by the child
        # process.
        try:
            os.execvp(args.command[0], args.command)
        except FileNotFoundError as e:
            print(f"dttracer: Error: Command not found: {e.filename}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"dttracer: An unexpected error occurred: {e}", file=sys.stderr)
            sys.exit(1)

if __name__ == "__main__":
    main()
