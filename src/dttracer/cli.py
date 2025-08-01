"""Command-line interface for dttracer."""

import os
import shlex
import subprocess
import sys
from typing import List, Optional

from . import context


def run_proxy(args: List[str]) -> None:
    """
    Proxies the execution of a command, injecting and propagating
    the tracing context.
    """
    ctx = context.get_current()
    if not ctx or not ctx.trace_id:
        # If no context exists, a new trace will be started by the
        # target application's instrumentation.
        pass
    else:
        # Propagate the current context to the child process via environment variables.
        # This is the primary mechanism for context propagation across local processes
        # and over SSH (as long as the remote shell inherits the environment).
        env = os.environ.copy()
        env[context.TRACE_ID_ENV_VAR] = ctx.trace_id
        if ctx.span_id:
            env[context.SPAN_ID_ENV_VAR] = ctx.span_id

        # Execute the command, replacing the current process.
        try:
            # Use os.execvpe to replace the current shell process with the target command.
            # This makes the tracing transparent to the user, as the proxy's PID
            # is inherited by the traced command.
            if not args:
                sys.exit("No command specified to run.")

            # When running over SSH, the command is often passed as a single string.
            # We need to handle this case.
            if len(args) == 1 and " " in args[0]:
                # shlex.split correctly handles quoted arguments.
                cmd_args = shlex.split(args[0])
            else:
                cmd_args = args

            cmd = cmd_args[0]
            cmd_args_args = cmd_args[1:]
            os.execvpe(cmd, [cmd] + cmd_args_args, env)
        except FileNotFoundError:
            sys.exit(f"Command not found: {cmd}")
        except Exception as e:
            sys.exit(f"Error executing command: {e}")
