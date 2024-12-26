import os
import uuid
import subprocess
import signal
from .span import Span
from .context import Context, DT_TRACER_ID_HEADER
from .exporters import get_exporter

# The name of the environment variable used to propagate the trace ID.
# Can be imported by other parts of the library for consistent naming.
TRACER_ID_ENV_VAR = 'DT_TRACER_ID'

class Tracer:
    def __init__(self, name="root", trace_id=None):
        self.name = name
        self.trace_id = trace_id or str(uuid.uuid4())
        self.context = Context(trace_id=self.trace_id)
        self.exit_code = 1  # Default to failure status
        # The exporter is determined by configuration
        self.exporter = get_exporter()

    def continue_trace(self, trace_id):
        """Updates the tracer to use an existing trace ID."""
        if not isinstance(trace_id, str) or not trace_id:
             log.warning(f"Invalid trace_id provided: '{trace_id}'. Starting a new trace.")
             return
        self.trace_id = trace_id
        self.context = Context(trace_id=self.trace_id)
        self.active_trace_id = self.trace_id

    def start_span(self, name, parent_context=None):
        return Span(name, self.context, parent_context)

    def finish_span(self, span):
        span.finish()
        self.exporter.export(span)

    def run_and_trace(self, command):
        """Executes a command and traces its execution."""
        # Create a root span for the entire command execution
        root_span = self.start_span(self.name)
        
        # Propagate context via environment variables
        env = os.environ.copy()
        env[TRACER_ID_ENV_VAR] = self.trace_id

        # The command can be a string or a list, Popen prefers a list.
        proc = subprocess.Popen(command, env=env)
        
        # This is a simplified example. A real implementation would handle
        # stdout/stderr capturing, and more complex signal handling.
        try:
            while proc.poll() is None:
                # In a more complex scenario, we could report heartbeats
                # or intermediate status here.
                pass
            self.exit_code = proc.returncode
            if self.exit_code != 0:
                root_span.set_error(f"Command failed with exit code {self.exit_code}")
        except KeyboardInterrupt:
            proc.send_signal(signal.SIGINT)
            proc.wait()
            root_span.set_error("Command interrupted by user (SIGINT)")
            raise
        except Exception as e:
            root_span.set_error(f"Unexpected error during command execution: {e}")
            raise
        finally:
            # Ensure the span is always finished and exported
            self.finish_span(root_span)
