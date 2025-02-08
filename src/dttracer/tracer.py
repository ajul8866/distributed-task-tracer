import time
import uuid
import traceback
import logging
from typing import Any, Callable, Dict, Optional

from . import context
from .span import Span
from .transport import SpanSender

logger = logging.getLogger(__name__)

class Tracer:
    _instance: Optional['Tracer'] = None
    _sender: Optional[SpanSender] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, '_initialized'):
            return
        self._initialized = True
        # Sender is lazily initialized or re-initialized on send failure
        self._sender = None

    @property
    def sender(self) -> SpanSender:
        # Ensure sender is re-created if it was closed or failed
        if self._sender is None:
            self._sender = SpanSender()
        return self._sender

    def start_span(self, name: str, payload: Optional[Dict[str, Any]] = None) -> Span:
        trace_id = context.get_trace_id()
        if not trace_id:
            trace_id = str(uuid.uuid4())
            context.set_trace_id(trace_id)

        span_id = str(uuid.uuid4())
        parent_span_id = context.get_span_id()

        context.set_span_id(span_id)
        context.push_span(span_id)

        span = Span(trace_id, span_id, parent_span_id, name, payload)
        span.start()
        return span

    def end_span(self, span: Span, status: str = "ok", error: Optional[str] = None):
        span.end()
        span.set_status(status)
        if error:
            span.set_error(error)
        context.pop_span()
        if context.get_span_count() == 0:
            context.clear()
        self._send_span(span)

    def _send_span(self, span: Span):
        try:
            self.sender.send_span(span.to_dict())
        except Exception as e:
            logger.error(f"Failed to send span '{span.name}': {e}")
            # The sender's internal logic will attempt to reconnect on next send.

    def close(self):
        if self._sender:
            self._sender.close()
            self._sender = None

    def trace(self, name: Optional[str] = None, payload: Optional[Dict[str, Any]] = None):
        def decorator(func: Callable):
            span_name = name or f"{func.__module__}.{func.__qualname__}"

            def wrapper(*args, **kwargs):
                span = self.start_span(span_name, payload)
                try:
                    result = func(*args, **kwargs)
                    self.end_span(span, status="ok")
                    return result
                except Exception as e:
                    # Ensure exception info is captured even if it's re-raised
                    error_str = f"{type(e).__name__}: {e}"
                    # Add traceback for better debugging
                    if hasattr(e, '__traceback__') and e.__traceback__:
                        tb_str = ''.join(traceback.format_exception(type(e), e, e.__traceback__))
                        error_str += f"\n--- Traceback ---\n{tb_str}"
                    self.end_span(span, status="error", error=error_str)
                    raise

            return wrapper

        return decorator

    def instrument_function(self, func: Callable, name: Optional[str] = None):
        span_name = name or f"{func.__module__}.{func.__qualname__}"

        def wrapper(*args, **kwargs):
            span = self.start_span(span_name)
            try:
                result = func(*args, **kwargs)
                self.end_span(span, status="ok")
                return result
            except Exception as e:
                self.end_span(span, status="error", error=f"{type(e).__name__}: {e}")
                raise

        return wrapper
