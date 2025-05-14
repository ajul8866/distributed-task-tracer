import unittest
from unittest.mock import MagicMock, patch
from concurrent.futures import ThreadPoolExecutor
import time

from dttracer import Tracer, trace, get_current_span, SpanKind
from dttracer.span import Span


class TestTracer(unittest.TestCase):
    def setUp(self):
        # Reset the singleton for each test
        Tracer._instance = None
        self.tracer = Tracer(service_name="test-service")

    def tearDown(self):
        # Clean up after each test
        self.tracer.shutdown()
        Tracer._instance = None

    def test_singleton(self):
        tracer2 = Tracer()
        self.assertIs(self.tracer, tracer2)

    def test_start_and_finish_span(self):
        span = self.tracer.start_span("test-operation")
        self.assertIsNotNone(span)
        self.assertEqual(span.operation_name, "test-operation")
        self.assertEqual(get_current_span(), span)

        self.tracer.finish_span(span)
        # After finishing, the parent (root) span should be active again
        self.assertIsNotNone(get_current_span())
        self.assertEqual(get_current_span().operation_name, "test-service")

    def test_context_manager_trace(self):
        with trace("context-manager-op") as span:
            self.assertIsNotNone(span)
            self.assertEqual(span.operation_name, "context-manager-op")
            self.assertEqual(get_current_span(), span)
        # Span should be finished and context reverted
        self.assertNotEqual(get_current_span(), span)

    @patch.object(Tracer, 'instrument_thread_pool')
    def test_trace_context_propagation_in_thread_pool(self, mock_instrument):
        """
        This test verifies that the instrument_thread_pool method is called
        when a new executor is created if the feature is enabled.
        The actual propagation logic is tested more directly below.
        """
        # This test is more about the 'integration' point if we were to
        # instrument pools automatically. For now, we test the manual call.
        with ThreadPoolExecutor(max_workers=2) as executor:
            self.tracer.instrument_thread_pool(executor)
            mock_instrument.assert_called_once_with(executor)

            def task():
                time.sleep(0.1)
                # Inside the task, the span from the main thread should be active
                span = get_current_span()
                self.assertIsNotNone(span)
                return span.operation_name

            # Start a parent span in the main thread
            with trace("parent-operation", kind=SpanKind.INTERNAL) as parent_span:
                future = executor.submit(task)
                result_operation_name = future.result()

            self.assertEqual(result_operation_name, "parent-operation")

    def test_manual_thread_pool_instrumentation(self):
        """Directly tests the context propagation mechanism provided by the instrumentation."""
        with ThreadPoolExecutor(max_workers=2) as executor:
            # Manually instrument the executor
            self.tracer.instrument_thread_pool(executor)

            def task():
                time.sleep(0.1)
                span = get_current_span()
                return span.trace_id if span else None

            # No parent span active
            future_no_parent = executor.submit(task)
            trace_id_no_parent = future_no_parent.result()
            # Should still get the root span's trace_id
            self.assertIsNotNone(trace_id_no_parent)

            # Parent span active
            with trace("parent-for-pool") as parent_span:
                future_with_parent = executor.submit(task)
                trace_id_with_parent = future_with_parent.result()

            self.assertEqual(trace_id_with_parent, parent_span.trace_id)
            self.assertEqual(trace_id_no_parent, trace_id_with_parent) # Should be same trace

    def test_double_instrumentation_is_idempotent(self):
        """Tests that instrumenting the same pool twice doesn't cause errors."""
        with ThreadPoolExecutor(max_workers=1) as executor:
            original_submit = executor.submit
            self.tracer.instrument_thread_pool(executor)
            # The original submit should now be our wrapped version
            self.assertNotEqual(executor.submit, original_submit)
            wrapped_submit = executor.submit

            # Instrument again
            self.tracer.instrument_thread_pool(executor)
            # It should still be the same wrapped version, not double-wrapped
            self.assertEqual(executor.submit, wrapped_submit)

            # And it should still work
            future = executor.submit(lambda: "ok")
            self.assertEqual(future.result(), "ok")


if __name__ == "__main__":
    unittest.main()
