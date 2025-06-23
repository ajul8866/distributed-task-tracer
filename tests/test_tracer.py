import pytest
from unittest.mock import patch

from dttracer import tracer
from dttracer.span import Span

@pytest.fixture
def mock_tracer():
    with patch('dttracer.tracer.tracer') as m:
        yield m


def test_start_span(mock_tracer):
    tracer.start_span("test_span")
    mock_tracer.start_span.assert_called_once_with("test_span")


def test_end_span(mock_tracer):
    tracer.end_span()
    mock_tracer.end_span.assert_called_once()


def test_span_with_none_tags():
    """Test that a Span object can be created and rendered with tags as None."""
    span = Span(
        operation_name="test_op",
        trace_id="trace123",
        span_id="span456",
        parent_span_id="parent789",
        start_time=0.0,
        end_time=1.0,
        tags=None,
        status=Span.Status.OK
    )
    assert span.tags is None
    # This would previously fail, now it should pass
    from dttracer.ui.tui import SpanDetails
    details_widget = SpanDetails()
    details_widget.render_span(span)
    assert "Tags:\n" in details_widget.renderable.plain
