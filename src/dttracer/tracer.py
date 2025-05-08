import uuid
import time
import random
from typing import Optional, List

from .span import Span, SpanKind
from .context import Context, ContextManager
from .settings import Settings
from .transport import Transport


class Tracer:
    def __init__(self, transport: Transport, settings: Settings):
        self.transport = transport
        self.settings = settings
        self.context_manager = ContextManager()
        self._sampler = self._get_sampler(settings.sampler_type, settings.sampler_param)

    def _get_sampler(self, sampler_type: str, sampler_param: float):
        if sampler_type == "always_on":
            return lambda trace_id: True
        if sampler_type == "always_off":
            return lambda trace_id: False
        if sampler_type == "probability":
            # Ensure the param is a valid probability between 0 and 1
            prob = max(0.0, min(1.0, sampler_param))
            # Use a stable hash function for deterministic sampling based on trace_id
            def should_sample(trace_id):
                # Convert a portion of the trace_id hex string to an int
                trace_id_int = int(trace_id[:8], 16)
                # Generate a float in the range [0.0, 1.0) from the hash
                random_val = (trace_id_int / (16**8 - 1)) * prob
                return random_val < prob
            return should_sample
        # Default to always on if an unknown type is provided
        return lambda trace_id: True

    def start_span(
        self,
        name: str,
        kind: SpanKind = SpanKind.INTERNAL,
        parent_context: Optional[Context] = None,
        attributes: Optional[dict] = None,
    ) -> Optional[Span]:
        ctx = parent_context or self.context_manager.get_current()
        trace_id = ctx.trace_id if ctx else str(uuid.uuid4())
        span_id = str(uuid.uuid4())

        # Sample the trace before creating the span
        if not self._sampler(trace_id):
            # If not sampled, create a non-recording span to manage the context
            # but don't record any events or send it to the backend.
            span = Span(trace_id, span_id, name, kind, start_time=time.time(), parent_context=ctx)
            span.set_recording(False)
            if attributes:
                span.set_attributes(attributes)
            self.context_manager.set_current(span.get_context())
            return span

        span = Span(trace_id, span_id, name, kind, start_time=time.time(), parent_context=ctx)

        if attributes:
            span.set_attributes(attributes)

        self.context_manager.set_current(span.get_context())
        return span

    def end_span(self, span: Span) -> None:
        if not span.is_recording():
            # If the span is non-recording, we just need to clear the context.
            # The context manager will handle setting the parent context if it exists.
            self.context_manager.clear(span.get_context())
            return

        span.end()
        self.context_manager.clear(span.get_context())
        self.transport.send_span(span)

    def get_current_span(self) -> Optional[Span]:
        # This is a simplified implementation. A real tracer would need to
        # keep a registry of active spans to return the actual Span object,
        # not just its context.
        # For now, this method is not used by the core logic.
        pass

    def flush(self) -> None:
        self.transport.flush()
