# distributed-task-tracer (dttracer)

A distributed tracing and debugging toolkit for CLI-based task pipelines and workflows.

### Features

-   Lightweight instrumentation via a Python library and a `dttracer` CLI proxy.
-   Distributed context propagation across scripts, SSH sessions, and Docker containers.
-   Central web UI and a TUI (Terminal UI) to visualize task graphs, timelines, and logs.
-   Automated correlation of errors and performance metrics across the entire task pipeline.

### Project Structure

This project is organized into the following key components:

-   `src/dttracer/`: The core Python library for instrumentation.
-   `src/dttracer/tracer.py`: Contains the core tracing logic, including the `Span` class which represents a single operation in a trace.
