import json
from typing import Dict, Any, List, Optional

from ..span import Span
from ..transport import send_http_request
from .base import BaseExporter


class APIExporter(BaseExporter):
    def __init__(self, endpoint: str, api_key: Optional[str] = None, headers: Optional[Dict[str, str]] = None):
        self.endpoint = endpoint.rstrip('/')
        self.api_key = api_key
        self.headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'dttracer/0.1.0',
        }
        if self.api_key:
            self.headers['Authorization'] = f'Bearer {self.api_key}'
        
        # Merge any additional headers, but allow ours to take precedence
        if headers:
            user_headers = {k: v for k, v in headers.items() if k not in self.headers}
            self.headers.update(user_headers)

    def export(self, spans: List[Span]) -> None:
        if not spans:
            return

        # Ensure all required attributes are present and serializable
        payload = [self._serialize_span(s) for s in spans]

        try:
            response = send_http_request(
                url=f'{self.endpoint}/spans',
                method='POST',
                data=json.dumps(payload),
                headers=self.headers,
            )
            response.raise_for_status()
        except Exception as e:
            # In a real application, you would log this error instead of printing
            print(f"APIExporter: Failed to send spans: {e}")
            
    def _serialize_span(self, span: Span) -> Dict[str, Any]:
        if span.parent_id:
            parent_context = {
                "trace_id": span.trace_id,
                "span_id": span.parent_id
            }
        else:
            parent_context = {}
            
        return {
            "trace_id": span.trace_id,
            "parent_span_id": span.parent_id,
            "span_id": span.span_id,
            "operation_name": span.operation_name,
            "start_time": span.start_time,
            "end_time": span.end_time,
            "tags": span.tags,
            "logs": span.logs,
            "service_name": span.service_name,
            "context": parent_context,
        }
