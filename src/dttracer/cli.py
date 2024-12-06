import subprocess
import sys
import os
import click
from . import __version__
from .tracer import trace_function

@click.group()
@click.version_option(version=__version__)
def cli():
    """Distributed Task Tracer (dttracer) CLI."""
    pass

@cli.command(context_settings=dict(ignore_unknown_options=True, allow_extra_args=True))
@click.argument('command', nargs=-1, required=True, type=click.UNPROCESSED)
def run(command):
    """Runs a command and traces its execution.

    The command and all its arguments are passed to a subprocess.
    dttracer instruments the process to capture trace data.
    """
    if not command:
        click.echo("Error: No command provided to run.", err=True)
        sys.exit(1)

    click.echo(f"Tracing command: {' '.join(command)}")

    # The child process must inherit the environment to receive the trace context.
    # We use os.environ.copy() to ensure the child process gets a copy of the current
    # process's environment, including any modifications made by dttracer.
    env = os.environ.copy()

    try:
        # Use the full path to the command to avoid issues with PATH manipulation
        executable_path = subprocess.check_output(["which", command[0]], env=env).decode().strip()
        full_command = [executable_path] + list(command[1:])

        # Use Popen for more control and to stream output in real-time
        process = subprocess.Popen(
            full_command,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,  # Line buffered
        )

        # Stream stdout and stderr
        while True:
            stdout_output = process.stdout.readline()
            stderr_output = process.stderr.readline()

            if stdout_output:
                click.echo(stdout_output, nl=False)
            if stderr_output:
                click.echo(stderr_output, nl=False, err=True)

            # Process has finished
            if process.poll() is not None:
                # Read any remaining output
                remaining_stdout, remaining_stderr = process.communicate()
                if remaining_stdout:
                    click.echo(remaining_stdout, nl=False)
                if remaining_stderr:
                    click.echo(remaining_stderr, nl=False, err=True)
                break

        sys.exit(process.returncode)

    except FileNotFoundError:
        click.echo(f"Error: Command not found: {command[0]}", err=True)
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        # This block is for check_output, kept for clarity if Popen logic changes
        click.echo(f"Error executing command: {e}", err=True)
        sys.exit(e.returncode)
    except Exception as e:
        click.echo(f"An unexpected error occurred: {e}", err=True)
        sys.exit(1)
