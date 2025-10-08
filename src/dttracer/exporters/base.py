import abc
import queue
import threading
from typing import List

from ..span import Span


class BaseExporter(abc.ABC):
    def __init__(self):
        # Use a queue with a maxsize to act as a buffer and block the producer
        # when it gets full, preventing runaway memory usage.
        self.queue = queue.Queue(maxsize=1000)
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._process_loop, daemon=True)
        self._thread.start()

    def export(self, span: Span):
        self.queue.put(span)

    def _process_loop(self):
        while not self._stop_event.is_set():
            try:
                # Use a timeout to periodically check the stop event
                span = self.queue.get(timeout=0.1)
                with self._lock:
                    self._export_span(span)
                self.queue.task_done()
            except queue.Empty:
                continue

    @abc.abstractmethod
    def _export_span(self, span: Span):
        ...

    def shutdown(self):
        self._stop_event.set()
        self._thread.join(timeout=5)
        # Process any remaining spans in the queue
        while not self.queue.empty():
            try:
                span = self.queue.get_nowait()
                with self._lock:
                    self._export_span(span)
            except queue.Empty:
                break
