"""Collects and buffers trace data from various sources."""

import abc
import threading
from typing import List, Any

from dttracer.span import Span
from dttracer.transport import Transport


class Collector(abc.ABC):
    """Abstract base class for trace collectors."""

    @abc.abstractmethod
    def collect(self, span: Span) -> None:
        """Collect a finished span."""
        pass

    @abc.abstractmethod
    def flush(self) -> None:
        """Flush any buffered spans to the transport layer."""
        pass


class DefaultCollector(Collector):
    """A default collector that buffers spans in memory."""

    def __init__(self, transport: Transport):
        self._transport = transport
        self._buffer: List[Span] = []
        self._lock = threading.Lock()
        # TODO: Make buffer size configurable
        self._buffer_limit = 100

    def collect(self, span: Span) -> None:
        """Collect a finished span into the buffer."""
        with self._lock:
            self._buffer.append(span)
            if len(self._buffer) >= self._buffer_limit:
                self.flush()

    def flush(self) -> None:
        """Send all buffered spans to the configured transport."""
        with self._lock:
            if not self._buffer:
                return
            spans_to_send = self._buffer
            self._buffer = []
        # This part can happen outside of the lock
        self._transport.send(spans_to_send)

    def shutdown(self) -> None:
        """Flush all remaining data before shutdown."""
        self.flush()


class NoopCollector(Collector):
    """A no-operation collector that discards all spans."""

    def collect(self, span: Span) -> None:
        """Discard the span."""
        pass

    def flush(self) -> None:
        """Do nothing."""
        pass
