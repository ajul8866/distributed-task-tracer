import argparse
import logging
import os
import sys

from . import __version__
from .tracer import Tracer
from .collector import Collector
from .transport import FileTransport, HttpTransport

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s in %(module)s: %(message)s',
)
log = logging.getLogger(__name__)


def run():
    parser = argparse.ArgumentParser(
        description="A distributed tracing and debugging toolkit for CLI-based task pipelines.",
        prog="dttracer"
    )

    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"dttracer {__version__}"
    )

    subparsers = parser.add_subparsers(dest="command", help="sub-command help")

    # 'run' command - a proxy for running a task
    run_parser = subparsers.add_parser(
        "run",
        help="Execute a command under a new trace"
    )
    run_parser.add_argument(
        "-n", "--name",
        help="A human-readable name for the new trace (span).",
        default="cli-task"
    )
    run_parser.add_argument(
        "-i", "--trace-id",
        help="Specify an existing trace ID to continue a trace."
    )
    run_parser.add_argument(
        "cmd",
        nargs=argparse.REMAINDER,
        help="The command and arguments to execute."
    )

    # 'collect' command - start the collector service
    collect_parser = subparsers.add_parser(
        "collect",
        help="Start the collector service to receive traces."
    )
    collect_parser.add_argument(
        "-p", "--port",
        type=int,
        help="Port for the collector to listen on.",
        default=4321
    )
    collect_parser.add_argument(
        "-t", "--transport",
        choices=["http", "file"],
        help="Transport mechanism for the collector.",
        default="file"
    )
    collect_parser.add_argument(
        "--output",
        help="Output file for the 'file' transport.",
        default="dttracer_spans.jsonl"
    )

    args = parser.parse_args()

    if args.command == "run":
        if not args.cmd:
            parser.error("the 'run' command requires a command to execute")
        log.info(f"Executing command '{' '.join(args.cmd)}' under trace '{args.name}'")

        tracer = Tracer(name=args.name)

        if args.trace_id:
            # Use os.environ to allow the tracer process to see the updated ID
            log.info(f"Continuing trace ID: {args.trace_id}")
            tracer.continue_trace(trace_id=args.trace_id)
            os.environ['DT_TRACER_ID'] = tracer.active_trace_id
        else:
            os.environ['DT_TRACER_ID'] = tracer.active_trace_id

        tracer.run_and_trace(args.cmd)
        sys.exit(tracer.exit_code)

    elif args.command == "collect":
        log.info(f"Starting collector on port {args.port} using {args.transport} transport.")
        transport = None
        if args.transport == "file":
            transport = FileTransport(args.output)
        elif args.transport == "http":
            transport = HttpTransport(port=args.port)
        
        collector = Collector(transport=transport)
        collector.start()
    else:
        parser.print_help()


if __name__ == "__main__":
    run()
