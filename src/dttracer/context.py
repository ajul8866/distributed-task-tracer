"""Context management for distributed tracing.

This module provides utilities for managing and propagating trace context,
allowing spans to be linked across different processes, services, and
components. The context is typically serialized and passed via headers,
environment variables, or other metadata carriers.

The primary data structure is the `SpanContext`, which holds the necessary
information to identify a trace and a specific span within that trace.
"""

import os
import uuid
from typing import Any, Dict, Optional

from .logger import get_logger

# Configure logger for this module
log = get_logger(__name__)


class SpanContext:
    """A container for trace context information.

    This object holds the identifiers that allow a trace to be reconstructed
    and a new span to be linked to an existing trace.
    """

    def __init__(
        self,
        trace_id: Optional[str] = None,
        span_id: Optional[str] = None,
        baggage: Optional[Dict[str, Any]] = None,
    ):
        """Initializes a SpanContext.

        Args:
            trace_id: The unique identifier for the entire trace. If None,
                a new UUID will be generated.
            span_id: The unique identifier for the current span. If None,
                a new UUID will be generated.
            baggage: A dictionary of user-defined key-value pairs to be
                propagated along with the context.
        """
        self.trace_id = trace_id or str(uuid.uuid4())
        self.span_id = span_id or str(uuid.uuid4())
        self.baggage = baggage or {}

    def to_headers(self) -> Dict[str, str]:
        """Serializes the context into a dictionary of headers.

        This is useful for injecting the context into network requests or
        other out-of-band communication channels.

        Returns:
            A dictionary representation of the context.
        """
        headers = {
            "x-dttracer-trace-id": self.trace_id,
            "x-dttracer-span-id": self.span_id,
        }
        # Prefix baggage items
        for key, value in self.baggage.items():
            headers[f"x-dttracer-baggage-{key}"] = str(value)
        return headers

    @classmethod
    def from_headers(cls, headers: Dict[str, str]) -> "SpanContext":
        """Deserializes a SpanContext from a dictionary of headers.

        Args:
            headers: A dictionary containing the context information.

        Returns:
            A SpanContext instance.
        """
        trace_id = headers.get("x-dttracer-trace-id") or str(uuid.uuid4())
        span_id = headers.get("x-dttracer-span-id") or str(uuid.uuid4())
        baggage = {
            key.replace("x-dttracer-baggage-", ""): value
            for key, value in headers.items()
            if key.startswith("x-dttracer-baggage-")
        }
        return cls(trace_id=trace_id, span_id=span_id, baggage=baggage)

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the context into a dictionary.

        Returns:
            A dictionary representation of the context.
        """
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "baggage": self.baggage,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SpanContext":
        """Deserializes a SpanContext from a dictionary.

        Args:
            data: A dictionary containing the context information.

        Returns:
            A SpanContext instance.
        """
        return cls(
            trace_id=data.get("trace_id"),
            span_id=data.get("span_id"),
            baggage=data.get("baggage"),
        )

    @classmethod
    def from_current_environment(cls) -> "SpanContext":
        """Creates a SpanContext from environment variables.

        This is the primary method for 'receiving' context in a new process,
        such as a script executed by the CLI proxy.

        Returns:
            A SpanContext instance, populated from environment variables
            or a new one if no context is found.
        """
        headers = {
            "x-dttracer-trace-id": os.getenv("DTT_TRACE_ID"),
            "x-dttracer-span-id": os.getenv("DTT_PARENT_SPAN_ID"),
        }
        baggage = {
            key.replace("DTT_BAGGAGE_", ""): value
            for key, value in os.environ.items()
            if key.startswith("DTT_BAGGAGE_")
        }
        # Merge baggage into headers for deserialization
        for key, value in baggage.items():
            headers[f"x-dttracer-baggage-{key}"] = value
        return cls.from_headers(headers)

    def __repr__(self) -> str:
        return (
            f"SpanContext(trace_id='{self.trace_id}',"
            f" span_id='{self.span_id}',"
            f" baggage={self.baggage})"
        )
