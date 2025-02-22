"""Transport layer for sending data to the collector."""

import socket
import json
from .settings import COLLECTOR_HOST, COLLECTOR_PORT


def send_span(data):
    """Sends a serialized span to the central collector."""
    if not COLLECTOR_HOST or not COLLECTOR_PORT:
        return
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect((COLLECTOR_HOST, COLLECTOR_PORT))
            # We send a simple JSON line. A real implementation might use
            # a more robust protocol like gRPC, protobuf, or a message queue.
            s.sendall(json.dumps(data).encode('utf-8') + b'\n')
    except ConnectionRefusedError:
        # Silently fail if the collector is not available, or log to stderr.
        # print(f"DTTracer: Could not connect to collector at {COLLECTOR_HOST}:{COLLECTOR_PORT}", file=sys.stderr)
        pass


def propagate_over_ssh(target_host, command, context_to_propagate):
    """Constructs an SSH command to execute with a propagated tracing context."""
    encoded_context = json.dumps(context_to_propagate)
    # The context is passed as an environment variable to the remote shell.
    # This assumes `dttracer run` is the entrypoint on the remote machine.
    # The `--context` flag will be handled by `dttracer.cli` on the remote side.
    return f"ssh {target_host} 'DTTRACER_CONTEXT={encoded_context} dttracer run {command}'"
