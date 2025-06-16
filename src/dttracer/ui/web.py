# -*- coding: utf-8 -*-
# Copyright 2023 The Distributed-Task-Tracer Authors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Web User Interface (Web UI) for the Tracer."""

from __future__ import annotations

import json
from typing import Any

from aiohttp import web
from aiohttp.web import Request, Response

from ..collector import Collector
from ..span import Span


class WebUI:
    """Web-based user interface for the tracer."""

    def __init__(self, collector: Collector, host: str = "localhost", port: int = 8080):
        self.collector = collector
        self.host = host
        self.port = port
        self.app = web.Application()
        self._setup_routes()

    def _setup_routes(self) -> None:
        """Configures the API routes for the web UI."""
        self.app.add_routes(
            [
                web.get("/", self._serve_index_html),
                web.get("/api/v1/traces", self._handle_get_traces),
                web.get("/api/v1/traces/{trace_id}", self._handle_get_trace),
                web.get("/api/v1/spans/{span_id}", self._handle_get_span),
            ]
        )

    async def _serve_index_html(self, request: Request) -> Response:
        """Serves the main HTML page for the web UI."""
        # In a real application, this would be a proper HTML file.
        # For this example, we serve a minimal placeholder.
        html_content = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Distributed Task Tracer</title>
            <style> body { font-family: sans-serif; padding: 2em; } </style>
        </head>
        <body>
            <h1>Distributed Task Tracer</h1>
            <div id="content">Loading...</div>
            <script>
                async function loadData() {
                    const response = await fetch('/api/v1/traces');
                    const traces = await response.json();
                    const contentDiv = document.getElementById('content');
                    contentDiv.innerHTML = '<pre>' + JSON.stringify(traces, null, 2) + '</pre>';
                }
                loadData();
            </script>
        </body>
        </html>
        """
        return Response(text=html_content, content_type="text/html")

    async def _handle_get_traces(self, request: Request) -> Response:
        """Handles GET requests to retrieve all trace summaries."""
        spans = self.collector.get_all_spans()
        # Group spans by trace_id
        traces: dict[str, list[Span]] = {}
        for span in spans:
            if span.trace_id not in traces:
                traces[span.trace_id] = []
            traces[span.trace_id].append(span)

        # Create a summary for each trace
        trace_summaries = []
        for trace_id, trace_spans in traces.items():
            start_time = min(s.start_time for s in trace_spans)
            end_time = max(s.end_time for s in trace_spans if s.end_time)
            duration_ms = (end_time - start_time).total_seconds() * 1000 if end_time else 0
            root_span = next((s for s in trace_spans if s.parent_span_id is None), trace_spans[0])
            error_count = sum(1 for s in trace_spans if s.status.is_error)

            trace_summaries.append(
                {
                    "traceId": trace_id,
                    "rootSpanName": root_span.operation_name,
                    "startTime": start_time.isoformat(),
                    "durationMs": duration_ms,
                    "spanCount": len(trace_spans),
                    "errorCount": error_count,
                }
            )

        return Response(text=json.dumps(trace_summaries), content_type="application/json")

    async def _handle_get_trace(self, request: Request) -> Response:
        """Handles GET requests to retrieve all spans for a specific trace."""
        trace_id = request.match_info.get("trace_id")
        if not trace_id:
            return Response(text="Bad Request: trace_id is missing", status=400)

        all_spans = self.collector.get_all_spans()
        trace_spans = [s for s in all_spans if s.trace_id == trace_id]

        # Convert Span objects to a JSON-serializable format
        span_dicts = [self._span_to_dict(s) for s in trace_spans]
        return Response(text=json.dumps(span_dicts), content_type="application/json")

    async def _handle_get_span(self, request: Request) -> Response:
        """Handles GET requests for a single span's details."""
        span_id = request.match_info.get("span_id")
        if not span_id:
            return Response(text="Bad Request: span_id is missing", status=400)

        span = self.collector.get_span(span_id)
        if not span:
            return Response(text="Span not found", status=404)

        span_dict = self._span_to_dict(span)
        return Response(text=json.dumps(span_dict), content_type="application/json")

    def _span_to_dict(self, span: Span) -> dict[str, Any]:
        """Converts a Span object to a JSON-serializable dictionary."""
        return {
            "spanId": span.span_id,
            "traceId": span.trace_id,
            "parentSpanId": span.parent_span_id,
            "operationName": span.operation_name,
            "startTime": span.start_time.isoformat(),
            "endTime": span.end_time.isoformat() if span.end_time else None,
            "serviceName": span.service_name,
            "resourceName": span.resource_name,
            "status": {
                "code": span.status.status_code,
                "description": span.status.description,
            },
            "events": [{"name": e.name, "timestamp": e.timestamp.isoformat(), "attributes": e.attributes} for e in span.events],
        }
