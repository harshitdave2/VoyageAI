"""
Tests for SSE streaming chunk schemas.

Covers:
  - Discriminated union parsing via ItineraryChunkAdapter
  - format_sse_event wire format output
  - Unknown type rejection
  - DoneChunk / ErrorChunk shape
"""

import json

import pytest
from pydantic import ValidationError

from schemas.streaming import (
    DayChunk,
    DoneChunk,
    ErrorChunk,
    ExplanationChunk,
    ItineraryChunkAdapter,
    StatusChunk,
    format_sse_event,
)


class TestStatusChunk:
    def test_valid_status_chunk(self):
        chunk = StatusChunk(message="Finding transport...", step=1, total_steps=5)
        assert chunk.type == "status"
        assert chunk.progress_pct == 20.0

    def test_step_ge_1(self):
        with pytest.raises(ValidationError):
            StatusChunk(message="x", step=0, total_steps=5)


class TestDoneChunk:
    def test_valid_done_chunk(self):
        chunk = DoneChunk(trip_id="abc", itinerary_id="xyz")
        assert chunk.type == "done"


class TestErrorChunk:
    def test_valid_error_chunk(self):
        chunk = ErrorChunk(message="LLM unavailable", code="llm_unavailable")
        assert chunk.type == "error"
        assert chunk.code == "llm_unavailable"


class TestDiscriminatedUnion:
    def test_parse_status_chunk(self):
        raw = {"type": "status", "message": "Starting", "step": 1, "total_steps": 5}
        chunk = ItineraryChunkAdapter.validate_python(raw)
        assert isinstance(chunk, StatusChunk)

    def test_parse_done_chunk(self):
        raw = {"type": "done", "trip_id": "t1", "itinerary_id": "i1"}
        chunk = ItineraryChunkAdapter.validate_python(raw)
        assert isinstance(chunk, DoneChunk)

    def test_parse_error_chunk(self):
        raw = {"type": "error", "message": "fail", "code": "route_not_found"}
        chunk = ItineraryChunkAdapter.validate_python(raw)
        assert isinstance(chunk, ErrorChunk)

    def test_unknown_type_raises(self):
        raw = {"type": "unknown_type", "data": "x"}
        with pytest.raises(ValidationError):
            ItineraryChunkAdapter.validate_python(raw)


class TestSSEFormat:
    def test_sse_format_structure(self):
        chunk = StatusChunk(message="Ready", step=1, total_steps=5)
        sse = format_sse_event(chunk)
        assert sse.startswith("event: message\n")
        assert sse.endswith("\n\n")

    def test_sse_data_is_valid_json(self):
        chunk = DoneChunk(trip_id="t1", itinerary_id="i1")
        sse = format_sse_event(chunk)
        data_line = [line for line in sse.split("\n") if line.startswith("data:")][0]
        payload = json.loads(data_line[len("data: "):])
        assert payload["type"] == "done"
        assert payload["trip_id"] == "t1"

    def test_custom_event_name(self):
        chunk = ErrorChunk(message="fail", code="err")
        sse = format_sse_event(chunk, event_name="error")
        assert sse.startswith("event: error\n")
