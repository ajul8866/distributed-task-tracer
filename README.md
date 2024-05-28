# distributed-task-tracer

A distributed tracing and debugging toolkit for CLI-based task pipelines and workflows.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

## Features

- Lightweight instrumentation via a Python library and a `dttracer` CLI proxy.
- Distributed context propagation across scripts, SSH sessions, and Docker containers.
- Central web UI and a TUI (Terminal UI) to visualize task graphs, timelines, and logs.
- Automated correlation of errors and performance metrics across the entire task pipeline.
