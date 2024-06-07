"""Core tracer functionality."""

import os
import json
import uuid
import time
from contextlib import contextmanager
from typing import Any, Dict, Optional, Generator


class DTracer:
    """Main class for creating and managing traces."""

    def __init__(self):
        self.trace_id: Optional[str] = None
        self.spans: list[Dict[str, Any]] = []
        self.context: Dict[str, str] = {}
        self._load_or_generate_context()

    def _load_or_generate_context(self):
        """Load context from env vars or generate a new trace ID."""
        self.trace_id = os.getenv("DT_TRACE_ID")
        if not self.trace_id:
            self.trace_id = str(uuid.uuid4())
            os.environ["DT_TRACE_ID"] = self.trace_id

        for key, value in os.environ.items():
            if key.startswith("DT_CTX_"):
                ctx_key = key[7:].lower()
                self.context[ctx_key] = value

    def _set_env_context(self):
        """Set the context in environment variables for child processes."""
        os.environ["DT_TRACE_ID"] = self.trace_id
        for key, value in self.context.items():
            os.environ[f"DT_CTX_{key.upper()}"] = value

    @contextmanager
    def trace(self,
              operation_name: str,
              service_name: str,
              tags: Optional[Dict[str, Any]] = None) -> Generator[None, None, None]:
        """A context manager for tracing a block of code."""
        self._set_env_context()
        start_time = time.time()
        span_id = str(uuid.uuid4())
        parent_span_id = os.getenv("DT_SPAN_ID")

        span_data = {
            "trace_id": self.trace_id,
            "span_id": span_id,
            "parent_span_id": parent_span_id,
            "operation_name": operation_name,
            "service_name": service_name,
            "start_time": start_time,
            "tags": tags or {},
            "context": self.context.copy(),
            "logs": [],
            "status": "ok",
        }
        self.spans.append(span_data)
        os.environ["DT_SPAN_ID"] = span_id

        try:
            yield
        except Exception as e:
            span_data["status"] = "error"
            span_data["error"] = str(e)
            raise
        finally:
            span_data["duration_ms"] = int((time.time() - start_time) * 1000)
            os.environ.pop("DT_SPAN_ID", None)
            self._publish_span(span_data)

    def _publish_span(self, span_data: Dict[str, Any]):
        """Publish the completed span to the backend."""
        # For now, just print to stderr. Will be replaced by a real reporter.
        print(f"DT_TRACE_DATA: {json.dumps(span_data)}", file=os.sys.stderr)


# Global tracer instance
_global_tracer = DTracer()


def trace(operation_name: str,
          service_name: str,
          tags: Optional[Dict[str, Any]] = None):
    """Proxy to the global tracer's trace method."""
    return _global_tracer.trace(operation_name, service_name, tags)


def finish_trace():
    """Informs the tracer that the execution is finished."""
    # This will be used to flush any buffered spans and close connections.
    # For the simple stderr reporter, it's a no-op.
    pass

