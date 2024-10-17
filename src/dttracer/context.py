import os
from contextlib import contextmanager
from uuid import uuid4
from typing import Dict, Any, Optional

_local = {}
_propagated_headers = {}

@contextmanager
def start_span(name: str, parent_span_id: Optional[str] = None):
    trace_id = get_trace_id()
    span_id = str(uuid4())
    parent_span_id = parent_span_id or get_current_span_id()
    
    context = {
        'name': name,
        'trace_id': trace_id,
        'span_id': span_id,
        'parent_span_id': parent_span_id,
    }
    
    push_context(context)
    try:
        yield context
    finally:
        pop_context()

def push_context(context: Dict[str, Any]):
    _local.setdefault('stack', []).append(context)

def pop_context() -> Optional[Dict[str, Any]]:
    return _local.get('stack', []).pop() if _local.get('stack') else None

def get_current_span_id() -> Optional[str]:
    stack = _local.get('stack')
    if stack:
        return stack[-1]['span_id']
    return None

def get_trace_id() -> str:
    stack = _local.get('stack')
    if stack:
        return stack[0]['trace_id']
    return str(uuid4())

def inject_headers(headers: Dict[str, str]):
    trace_id = get_trace_id()
    span_id = get_current_span_id()
    if trace_id and span_id:
        headers['X-Trace-Id'] = trace_id
        headers['X-Parent-Span-Id'] = span_id
    return headers

def extract_headers(headers: Dict[str, str]):
    trace_id = headers.get('X-Trace-Id')
    parent_span_id = headers.get('X-Parent-Span-Id')
    
    if trace_id and parent_span_id:
        context = {
            'trace_id': trace_id,
            'span_id': str(uuid4()),
            'parent_span_id': parent_span_id,
        }
        push_context(context)
    return context

def serialize_context() -> str:
    context = {
        'trace_id': get_trace_id(),
        'parent_span_id': get_current_span_id()
    }
    return f"{context['trace_id']}:{context['parent_span_id']}"

def deserialize_context(context_str: str):
    parts = context_str.split(':')
    if len(parts) == 2:
        trace_id, parent_span_id = parts
        context = {
            'trace_id': trace_id,
            'span_id': str(uuid4()),
            'parent_span_id': parent_span_id,
        }
        push_context(context)
        return context
    return {}
