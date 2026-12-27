"""
Integration tests for the full generation pipeline — Phase 8B+8C.

These tests wire together:
  GenerationOrchestrator
  → PlanningContextBuilder (mocked to skip real DB)
  → TripAnalysisService (uses MockLLMProvider with correct JSON format)
  → DayStrategyService (uses MockLLMProvider with correct JSON format)
  → ItineraryGenerationService (uses MockLLMProvider with correct JSON format)
  → ItineraryPersistenceService (mocked to skip real DB writes)

All three AI services use MockLLMProvider (zero real API calls).
LLM responses are provided in the exact schema format each service expects.

Covers:
  TestFullPipelineHappyPath
    - Full pipeline produces DoneChunk as final event
    - Day chunk count equals trip.num_days
    - No error chunks emitted on happy path
    - Status chunks include "Initializing", "Analyzing trip", "Generating itinerary"
    - persist() called on success
    - mark_failed() NOT called on success

  TestFullPipelineErrorRecovery
    - When analysis service raises LLMValidationError → ErrorChunk emitted
    - mark_failed called with a non-empty reason

  TestFullPipelineMultiDayScaling
    - 1-day trip: 1 DayChunk, final DoneChunk
    - 3-day trip: 3 DayChunks, final DoneChunk
    - 5-day trip: 5 DayChunks, final DoneChunk

  TestFullPipelineMetadata
    - persist() receives generation_meta with pipeline_version == "8B"
    - persist() receives itinerary with correct destination_city
"""

from __future__ import annotations

import asyncio
import json
from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from services.ai.provider.base import LLMValidationError
from services.ai.provider.mock import MockLLMProvider
from services.ai.prompts.registry import create_default_registry
from services.ai.prompts.renderer import PromptRenderer
from services.generation.context_builder import PlanningContextBuilder
from services.generation.orchestrator import GenerationOrchestrator
from services.generation.persistence import ItineraryPersistenceService
from services.ai.context import PlanningContext


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class _FakeConstraintSet:
    class _Pref:
        dietary_restrictions = ()
        interests = ("beaches", "heritage")
        pace = "moderate"
    class _Mob:
        requires_wheelchair_access = False
        max_walking_minutes = None
        notes = ""
    class _Travel:
        allowed_modes = ("flight",)
        preferred_modes = ("flight",)
        direct_only = False
    class _Budget:
        total_budget = Decimal("50000")
        currency = "INR"
        activities_daily = None
        food_daily = None
        local_travel_daily = None
    class _Accommodation:
        style = "mid_range"
    preference_constraint    = _Pref()
    mobility_constraint      = _Mob()
    travel_constraint        = _Travel()
    budget_constraint        = _Budget()
    accommodation_constraint = _Accommodation()
    is_valid                 = True
    violation_count          = 0


def _make_planning_context(num_days: int = 3, trip_id: str = "trip-integration-001") -> PlanningContext:
    return PlanningContext(
        trip_id=trip_id,
        origin_city="Mumbai",
        destination_city="Goa",
        departure_date=date(2026, 12, 10),
        num_days=num_days,
        num_travelers=2,
        constraint_set=_FakeConstraintSet(),
    )


def _make_trip(num_days: int = 3) -> MagicMock:
    trip = MagicMock()
    trip.id = uuid4()
    trip.num_days = num_days
    trip.destination_city = "Goa"
    trip.origin_city = "Mumbai"
    trip.status = "generating"
    return trip


def _make_mock_db() -> AsyncMock:
    db = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    return db


def _make_mock_context_builder(num_days: int) -> MagicMock:
    builder = MagicMock(spec=PlanningContextBuilder)
    builder.build = AsyncMock(return_value=_make_planning_context(num_days))
    return builder


def _make_mock_persistence() -> MagicMock:
    svc = MagicMock(spec=ItineraryPersistenceService)
    orm = MagicMock()
    orm.id = uuid4()
    svc.persist = AsyncMock(return_value=(orm, []))
    svc.mark_failed = AsyncMock()
    return svc


def _decision(value: str) -> dict:
    """Helper to build a PlanningDecisionPayload dict."""
    return {"value": value, "confidence": 0.85, "reason": f"Test reason for {value}."}


def _build_analysis_response() -> str:
    """
    Valid TripAnalysisResponse JSON.
    Each strategy field must be {"value": ..., "confidence": ..., "reason": ...}.
    trip_style must be one of: adventure, cultural, relaxed, mixed, business.
    pacing must be one of: leisurely, balanced, intensive.
    activity_density must be one of: sparse, moderate, dense.
    """
    return json.dumps({
        "trip_style": _decision("relaxed"),
        "activity_density": _decision("moderate"),
        "pacing": _decision("balanced"),
        "hotel_zone_strategy": _decision("North Goa coastal strip"),
        "transport_strategy": _decision("taxi"),
        "food_strategy": _decision("mid-range restaurants"),
        "priority_categories": _decision("beaches, heritage, food"),
        "overall_confidence": 0.87,
        "planning_notes": "Visit between October and February.",
    })


def _build_strategy_response(num_days: int) -> str:
    """
    Valid DayStrategyResponse JSON.
    Each day must have day_number, theme, intensity, focus_categories,
    budget_weight, confidence, reason.
    """
    days_strategy = []
    for i in range(num_days):
        theme = "arrival" if i == 0 else ("departure" if i == num_days - 1 and num_days > 1 else "exploration")
        days_strategy.append({
            "day_number": i + 1,
            "theme": theme,
            "intensity": "moderate" if theme == "exploration" else "light",
            "focus_categories": ["beaches", "heritage"],
            "budget_weight": 0.5 if theme in ("arrival", "departure") else 1.0,
            "confidence": 0.85,
            "reason": f"Day {i+1} strategy reason.",
        })
    return json.dumps({
        "days": days_strategy,
        "overall_confidence": 0.85,
        "planning_notes": "Good plan for the trip.",
    })


def _build_itinerary_response(num_days: int) -> str:
    """
    Valid itinerary generation JSON response.
    The ItineraryGenerationService schema for each day's activities.
    """
    itin_days = []
    for i in range(num_days):
        day_num = i + 1
        if day_num == 1:
            activities = [
                {"sequence": 1, "time": "15:00", "activity_type": "transport_arrive",
                 "title": "Fly to Goa", "description": "Arrive at Dabolim airport."},
                {"sequence": 2, "time": "17:00", "activity_type": "hotel_checkin",
                 "title": "Check in", "description": "Check in to hotel."},
                {"sequence": 3, "time": "20:00", "activity_type": "meal",
                 "title": "Welcome dinner", "description": "Seafood dinner."},
            ]
            title = "Arrival in Goa"
        elif day_num == num_days and num_days > 1:
            activities = [
                {"sequence": 1, "time": "09:00", "activity_type": "meal",
                 "title": "Breakfast", "description": "Final breakfast."},
                {"sequence": 2, "time": "11:00", "activity_type": "hotel_checkout",
                 "title": "Check out", "description": "Check out from hotel."},
                {"sequence": 3, "time": "14:00", "activity_type": "transport_depart",
                 "title": "Fly home", "description": "Depart from airport."},
            ]
            title = "Departure Day"
        else:
            activities = [
                {"sequence": 1, "time": "09:00", "activity_type": "meal",
                 "title": "Breakfast", "description": "Hotel breakfast."},
                {"sequence": 2, "time": "10:30", "activity_type": "attraction",
                 "title": "Basilica of Bom Jesus", "description": "UNESCO heritage church."},
                {"sequence": 3, "time": "13:00", "activity_type": "meal",
                 "title": "Lunch", "description": "Seafood lunch."},
                {"sequence": 4, "time": "15:00", "activity_type": "attraction",
                 "title": "Calangute Beach", "description": "Relax at the beach."},
            ]
            title = f"Exploration Day {day_num}"

        itin_days.append({
            "day_number": day_num,
            "title": title,
            "activities": activities,
            "hotel_name": "Taj Fort Aguada",
            "hotel_zone": "North Goa",
            "meals_summary": ["Breakfast: hotel buffet"],
            "ai_notes": f"Tips for day {day_num}.",
        })

    return json.dumps({
        "days": itin_days,
        "overall_confidence": 0.88,
        "planning_notes": "Best visited October to February.",
    })


def _build_llm_responses(num_days: int) -> list[str]:
    """
    Build the response queue for MockLLMProvider.

    TripAnalysisService has max_retries=2, so it may consume up to 2
    responses before succeeding or failing. We pre-load 2 identical
    analysis responses so that even if a retry occurs, the second attempt
    still gets a valid TripAnalysisResponse.

    Queue order:
      [0] analysis response (attempt 1)
      [1] analysis response (attempt 2 — retry safety)
      [2] strategy response
      [3] itinerary response
    """
    analysis = _build_analysis_response()
    return [
        analysis,
        analysis,  # retry-safe duplicate
        _build_strategy_response(num_days),
        _build_itinerary_response(num_days),
    ]


async def _drain(orchestrator: GenerationOrchestrator, trip, db) -> list[dict]:
    chunks = []
    async for chunk in orchestrator.generate(trip, db):
        chunks.append(chunk)
    return _parse(chunks)


def _parse(chunks: list[str]) -> list[dict]:
    parsed = []
    for chunk in chunks:
        for line in chunk.split("\n"):
            if line.startswith("data: "):
                parsed.append(json.loads(line[len("data: "):]))
    return parsed


def _make_orchestrator(num_days: int, responses: list[str] | None = None) -> tuple:
    mock_llm = MockLLMProvider(responses=responses or _build_llm_responses(num_days))
    mock_persist = _make_mock_persistence()
    mock_builder = _make_mock_context_builder(num_days)
    orch = GenerationOrchestrator(
        provider=mock_llm,
        renderer=PromptRenderer(),
        registry=create_default_registry(),
        context_builder=mock_builder,
        persistence_service=mock_persist,
    )
    return orch, mock_persist


# ---------------------------------------------------------------------------
# TestFullPipelineHappyPath
# ---------------------------------------------------------------------------

class TestFullPipelineHappyPath:

    def test_done_chunk_is_final_event(self):
        trip = _make_trip(num_days=3)
        db = _make_mock_db()
        orch, _ = _make_orchestrator(num_days=3)
        parsed = asyncio.run(_drain(orch, trip, db))
        assert parsed[-1]["type"] == "done", f"Last event was {parsed[-1]['type']!r}"

    def test_no_error_chunks_on_happy_path(self):
        trip = _make_trip(num_days=3)
        db = _make_mock_db()
        orch, _ = _make_orchestrator(num_days=3)
        parsed = asyncio.run(_drain(orch, trip, db))
        error_chunks = [c for c in parsed if c["type"] == "error"]
        assert not error_chunks, f"Unexpected error chunks: {error_chunks}"

    def test_status_chunk_initializing_present(self):
        trip = _make_trip(num_days=3)
        db = _make_mock_db()
        orch, _ = _make_orchestrator(num_days=3)
        parsed = asyncio.run(_drain(orch, trip, db))
        messages = [c["message"] for c in parsed if c["type"] == "status"]
        assert "Initializing" in messages

    def test_status_chunk_analyzing_trip_present(self):
        trip = _make_trip(num_days=3)
        db = _make_mock_db()
        orch, _ = _make_orchestrator(num_days=3)
        parsed = asyncio.run(_drain(orch, trip, db))
        messages = [c["message"] for c in parsed if c["type"] == "status"]
        assert "Analyzing trip" in messages

    def test_status_chunk_generating_itinerary_present(self):
        trip = _make_trip(num_days=3)
        db = _make_mock_db()
        orch, _ = _make_orchestrator(num_days=3)
        parsed = asyncio.run(_drain(orch, trip, db))
        messages = [c["message"] for c in parsed if c["type"] == "status"]
        assert "Generating itinerary" in messages

    def test_persist_called_on_success(self):
        trip = _make_trip(num_days=3)
        db = _make_mock_db()
        orch, mock_persist = _make_orchestrator(num_days=3)
        asyncio.run(_drain(orch, trip, db))
        mock_persist.persist.assert_called_once()

    def test_mark_failed_not_called_on_success(self):
        trip = _make_trip(num_days=3)
        db = _make_mock_db()
        orch, mock_persist = _make_orchestrator(num_days=3)
        asyncio.run(_drain(orch, trip, db))
        mock_persist.mark_failed.assert_not_called()


# ---------------------------------------------------------------------------
# TestFullPipelineErrorRecovery
# ---------------------------------------------------------------------------

class TestFullPipelineErrorRecovery:

    def _run_with_bad_analysis(self) -> tuple[list[dict], MagicMock]:
        """Feed an invalid JSON to the analysis service to trigger error path."""
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        mock_persist = _make_mock_persistence()
        mock_builder = _make_mock_context_builder(2)

        # Deliberately invalid JSON — fails schema validation
        mock_llm = MockLLMProvider(responses=[
            '{"not_a_valid_field": "garbage"}',  # TripAnalysisService will reject
        ])
        orch = GenerationOrchestrator(
            provider=mock_llm,
            renderer=PromptRenderer(),
            registry=create_default_registry(),
            context_builder=mock_builder,
            persistence_service=mock_persist,
        )
        parsed = asyncio.run(_drain(orch, trip, db))
        return parsed, mock_persist

    def test_analysis_error_emits_error_chunk(self):
        parsed, _ = self._run_with_bad_analysis()
        error_chunks = [c for c in parsed if c["type"] == "error"]
        assert len(error_chunks) == 1

    def test_analysis_error_calls_mark_failed(self):
        _, mock_persist = self._run_with_bad_analysis()
        mock_persist.mark_failed.assert_called_once()

    def test_mark_failed_reason_is_non_empty(self):
        _, mock_persist = self._run_with_bad_analysis()
        call_kwargs = mock_persist.mark_failed.call_args.kwargs
        reason = call_kwargs.get("reason", "")
        assert len(reason) > 0


# ---------------------------------------------------------------------------
# TestFullPipelineMultiDayScaling
# ---------------------------------------------------------------------------

class TestFullPipelineMultiDayScaling:

    def _run(self, num_days: int) -> list[dict]:
        trip = _make_trip(num_days=num_days)
        db = _make_mock_db()
        orch, _ = _make_orchestrator(num_days=num_days)
        return asyncio.run(_drain(orch, trip, db))

    def test_one_day_trip_has_one_day_chunk(self):
        parsed = self._run(1)
        day_chunks = [c for c in parsed if c["type"] == "day"]
        assert len(day_chunks) == 1

    def test_three_day_trip_has_three_day_chunks(self):
        parsed = self._run(3)
        day_chunks = [c for c in parsed if c["type"] == "day"]
        assert len(day_chunks) == 3

    def test_five_day_trip_has_five_day_chunks(self):
        parsed = self._run(5)
        day_chunks = [c for c in parsed if c["type"] == "day"]
        assert len(day_chunks) == 5

    def test_all_trip_lengths_produce_done_chunk(self):
        for num_days in (1, 2, 3, 5):
            parsed = self._run(num_days)
            assert parsed[-1]["type"] == "done", (
                f"num_days={num_days}: last chunk was {parsed[-1]['type']!r}"
            )


# ---------------------------------------------------------------------------
# TestFullPipelineMetadata
# ---------------------------------------------------------------------------

class TestFullPipelineMetadata:

    def test_persist_receives_generation_meta_with_pipeline_version(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, mock_persist = _make_orchestrator(num_days=2)
        asyncio.run(_drain(orch, trip, db))

        meta = mock_persist.persist.call_args.kwargs["generation_meta"]
        assert meta["pipeline_version"] == "8B"

    def test_persist_receives_itinerary_with_correct_destination(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, mock_persist = _make_orchestrator(num_days=2)
        asyncio.run(_drain(orch, trip, db))

        itinerary = mock_persist.persist.call_args.kwargs["itinerary"]
        assert itinerary.destination_city == "Goa"

    def test_persist_receives_itinerary_with_correct_num_days(self):
        trip = _make_trip(num_days=3)
        db = _make_mock_db()
        orch, mock_persist = _make_orchestrator(num_days=3)
        asyncio.run(_drain(orch, trip, db))

        itinerary = mock_persist.persist.call_args.kwargs["itinerary"]
        assert itinerary.num_days == 3

    def test_generation_meta_contains_started_at(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, mock_persist = _make_orchestrator(num_days=2)
        asyncio.run(_drain(orch, trip, db))

        meta = mock_persist.persist.call_args.kwargs["generation_meta"]
        assert "started_at" in meta
        assert meta["started_at"]  # non-empty
