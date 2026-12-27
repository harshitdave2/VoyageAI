"""
Unit tests for GenerationOrchestrator — Phase 8B.

Tests the full SSE chunk lifecycle, error routing, GeneratorExit disconnect
handling, generation metadata contents, and context builder delegation.

All tests:
  - Use AsyncMock for the three AI services (not the LLM provider directly)
  - Mock PlanningContextBuilder.build() to skip real DB enrichment
  - Mock ItineraryPersistenceService to skip DB writes
  - Collect chunks via an async helper that drains the generator

Covers:
  TestOrchestratorHappyPath
    - Chunk sequence: Status×9 → DayChunk×N → ExplanationChunk → Status → DoneChunk
    - Day chunk count matches num_days
    - DoneChunk has correct trip_id
    - ExplanationChunk emitted when planning_notes present
    - trip_id preserved in DoneChunk

  TestOrchestratorErrorPaths
    - LLMValidationError → ErrorChunk.code == "llm_validation_error"
    - LLMTimeoutError → ErrorChunk.code == "llm_timeout"
    - LLMRateLimitError → ErrorChunk.code == "llm_rate_limit"
    - Persistence failure → ErrorChunk.code raised
    - Error path: mark_failed() called
    - Error path: no DoneChunk emitted

  TestOrchestratorDisconnect
    - GeneratorExit → mark_failed() called
    - GeneratorExit → failure_reason contains phase
    - No DoneChunk emitted on disconnect

  TestOrchestratorMetadata
    - generation_meta contains all required keys
    - pipeline_version == "8B"
    - generation_status == "completed"
    - started_at is ISO string

  TestContextBuilderDelegation
    - context_builder.build() called exactly once per generate()
    - context_builder.build() called with trip and db args
"""

from __future__ import annotations

import asyncio
import json
from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from services.ai.analysis.domain import (
    PlanningDecision,
    TripAnalysis,
    TripStrategy,
)
from services.ai.context import PlanningContext
from services.ai.day_strategy.domain import (
    DayIntensity,
    DayStrategy,
    DayTheme,
    TripDayPlan,
)
from services.ai.itinerary.domain import (
    ActivityType,
    GeneratedActivity,
    GeneratedDay,
    GeneratedItinerary,
    ItineraryGenerationLog,
)
from services.ai.provider.base import LLMRateLimitError, LLMTimeoutError, LLMValidationError
from services.ai.prompts.registry import create_default_registry
from services.ai.prompts.renderer import PromptRenderer
from services.generation.orchestrator import GenerationOrchestrator
from services.generation.persistence import ItineraryPersistenceService
from services.generation.context_builder import PlanningContextBuilder


# ---------------------------------------------------------------------------
# Domain object factory helpers
# ---------------------------------------------------------------------------

class _FakeConstraintSet:
    class _Pref:
        dietary_restrictions = ()
        interests = ("beaches",)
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
        total_budget = Decimal("25000")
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


def _make_trip(num_days: int = 3) -> MagicMock:
    trip = MagicMock()
    trip.id = uuid4()
    trip.num_days = num_days
    trip.destination_city = "Goa"
    trip.origin_city = "Mumbai"
    trip.status = "generating"
    return trip


def _make_planning_context(num_days: int = 3, trip_id: str = "trip-001") -> PlanningContext:
    return PlanningContext(
        trip_id=trip_id,
        origin_city="Mumbai",
        destination_city="Goa",
        departure_date=date(2026, 12, 1),
        num_days=num_days,
        num_travelers=2,
        constraint_set=_FakeConstraintSet(),
    )


def _make_planning_decision(value: str = "leisure") -> PlanningDecision:
    return PlanningDecision(value=value, confidence=0.85, reason="Test reason.")


def _make_analysis() -> TripAnalysis:
    strategy = TripStrategy(
        trip_style=_make_planning_decision("leisure"),
        activity_density=_make_planning_decision("moderate"),
        pacing=_make_planning_decision("balanced"),
        hotel_zone_strategy=_make_planning_decision("North Goa"),
        transport_strategy=_make_planning_decision("taxi"),
        food_strategy=_make_planning_decision("mid-range restaurants"),
        priority_categories=_make_planning_decision("beaches, heritage"),
    )
    return TripAnalysis(
        trip_id="trip-001",
        destination_city="Goa",
        origin_city="Mumbai",
        strategy=strategy,
        overall_confidence=0.85,
        planning_notes="Best in winter.",
    )


def _make_day_plan(num_days: int = 3) -> TripDayPlan:
    days = tuple(
        DayStrategy(
            day_number=i + 1,
            theme=DayTheme.ARRIVAL if i == 0 else DayTheme.EXPLORATION,
            intensity=DayIntensity.MODERATE,
            focus_categories=["beaches"],
            budget_weight=1.0,
            budget_target_amount=Decimal("500.00"),
            confidence=0.85,
            reason="Test.",
        )
        for i in range(num_days)
    )
    return TripDayPlan(
        trip_id="trip-001",
        destination_city="Goa",
        num_days=num_days,
        days=days,
        overall_confidence=0.85,
    )


def _make_generated_day(day_number: int) -> GeneratedDay:
    return GeneratedDay(
        day_number=day_number,
        date=date(2026, 12, day_number),
        title=f"Day {day_number}",
        theme="exploration",
        intensity="moderate",
        activities=(
            GeneratedActivity(
                sequence=1,
                time="09:00",
                activity_type=ActivityType.ATTRACTION,
                title="Test attraction",
                description="A great place to visit.",
            ),
        ),
        ai_notes="Enjoy!",
        daily_cost_activities=Decimal("500"),
        daily_cost_hotel=Decimal("1000"),
        daily_cost_food=Decimal("300"),
    )


def _make_itinerary(num_days: int = 3) -> GeneratedItinerary:
    days = tuple(_make_generated_day(i + 1) for i in range(num_days))
    return GeneratedItinerary(
        trip_id="trip-001",
        destination_city="Goa",
        origin_city="Mumbai",
        num_days=num_days,
        days=days,
        overall_confidence=0.87,
        planning_notes="Best visited in winter.",
    )


def _make_gen_log(itinerary: GeneratedItinerary) -> ItineraryGenerationLog:
    return ItineraryGenerationLog.from_itinerary(
        itinerary,
        retry_count=0,
        llm_model="mock/mock",
        latency_ms=50.0,
        prompt_tokens=100,
        completion_tokens=200,
    )


def _make_mock_db() -> AsyncMock:
    db = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    return db


def _make_mock_persistence() -> MagicMock:
    svc = MagicMock(spec=ItineraryPersistenceService)
    itin_orm = MagicMock()
    itin_orm.id = uuid4()
    svc.persist = AsyncMock(return_value=(itin_orm, []))
    svc.mark_failed = AsyncMock()
    return svc


def _make_mock_context_builder(num_days: int = 3) -> MagicMock:
    builder = MagicMock(spec=PlanningContextBuilder)
    builder.build = AsyncMock(return_value=_make_planning_context(num_days))
    return builder


def _make_orchestrator_with_mocked_services(
    num_days: int = 3,
    analysis_error: Exception | None = None,
    persistence_error: Exception | None = None,
    mock_persistence: MagicMock | None = None,
    mock_context_builder: MagicMock | None = None,
) -> tuple[GenerationOrchestrator, MagicMock, MagicMock]:
    """
    Build an orchestrator where the 3 AI services are mocked at the
    service level (not the LLM level). Returns (orchestrator, mock_persist, mock_builder).
    """
    from services.ai.provider.mock import MockLLMProvider

    mock_persist = mock_persistence or _make_mock_persistence()
    mock_builder = mock_context_builder or _make_mock_context_builder(num_days)

    itin = _make_itinerary(num_days)
    gen_log = _make_gen_log(itin)
    analysis = _make_analysis()
    day_plan = _make_day_plan(num_days)

    orch = GenerationOrchestrator(
        provider=MockLLMProvider(),  # unused since we patch services below
        renderer=PromptRenderer(),
        registry=create_default_registry(),
        context_builder=mock_builder,
        persistence_service=mock_persist,
    )

    # Patch the three AI services on the orchestrator instance
    if analysis_error:
        orch._analysis_service = MagicMock()
        orch._analysis_service.analyse = AsyncMock(side_effect=analysis_error)
    else:
        orch._analysis_service = MagicMock()
        orch._analysis_service.analyse = AsyncMock(return_value=(analysis, None))

    orch._day_strategy_service = MagicMock()
    orch._day_strategy_service.plan = AsyncMock(return_value=(day_plan, None))

    orch._itinerary_service = MagicMock()
    orch._itinerary_service.generate = AsyncMock(return_value=(itin, gen_log))

    if persistence_error:
        mock_persist.persist = AsyncMock(side_effect=persistence_error)

    return orch, mock_persist, mock_builder


async def _collect_chunks(orchestrator: GenerationOrchestrator, trip, db) -> list[str]:
    chunks = []
    async for chunk in orchestrator.generate(trip, db):
        chunks.append(chunk)
    return chunks


def _parse_chunks(chunks: list[str]) -> list[dict]:
    parsed = []
    for chunk in chunks:
        for line in chunk.split("\n"):
            if line.startswith("data: "):
                data = json.loads(line[len("data: "):])
                parsed.append(data)
    return parsed


# ---------------------------------------------------------------------------
# TestOrchestratorHappyPath
# ---------------------------------------------------------------------------

class TestOrchestratorHappyPath:

    def test_done_chunk_is_last_event(self):
        trip = _make_trip(num_days=3)
        db = _make_mock_db()
        orch, _, _ = _make_orchestrator_with_mocked_services(num_days=3)
        chunks = asyncio.run(_collect_chunks(orch, trip, db))
        parsed = _parse_chunks(chunks)
        assert parsed[-1]["type"] == "done", f"Last chunk was {parsed[-1]['type']!r}, expected 'done'"

    def test_done_chunk_has_correct_trip_id(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, _, _ = _make_orchestrator_with_mocked_services(num_days=2)
        chunks = asyncio.run(_collect_chunks(orch, trip, db))
        parsed = _parse_chunks(chunks)
        done = next(c for c in parsed if c["type"] == "done")
        assert done["trip_id"] == str(trip.id)

    def test_day_chunk_count_matches_num_days(self):
        for num_days in (1, 3, 5):
            trip = _make_trip(num_days=num_days)
            db = _make_mock_db()
            orch, _, _ = _make_orchestrator_with_mocked_services(num_days=num_days)
            chunks = asyncio.run(_collect_chunks(orch, trip, db))
            parsed = _parse_chunks(chunks)
            day_chunks = [c for c in parsed if c["type"] == "day"]
            assert len(day_chunks) == num_days, (
                f"num_days={num_days}: Expected {num_days} DayChunks, got {len(day_chunks)}"
            )

    def test_status_chunks_precede_day_chunks(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, _, _ = _make_orchestrator_with_mocked_services(num_days=2)
        chunks = asyncio.run(_collect_chunks(orch, trip, db))
        parsed = _parse_chunks(chunks)
        first_day_idx = next(i for i, c in enumerate(parsed) if c["type"] == "day")
        status_before_first_day = [c for c in parsed[:first_day_idx] if c["type"] == "status"]
        assert len(status_before_first_day) >= 9

    def test_explanation_chunk_emitted_when_planning_notes_present(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, _, _ = _make_orchestrator_with_mocked_services(num_days=2)
        chunks = asyncio.run(_collect_chunks(orch, trip, db))
        parsed = _parse_chunks(chunks)
        explanation_chunks = [c for c in parsed if c["type"] == "explanation"]
        assert len(explanation_chunks) >= 1, "Expected ExplanationChunk when planning_notes is present"

    def test_first_status_chunk_message_is_initializing(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, _, _ = _make_orchestrator_with_mocked_services(num_days=2)
        chunks = asyncio.run(_collect_chunks(orch, trip, db))
        parsed = _parse_chunks(chunks)
        first_status = next(c for c in parsed if c["type"] == "status")
        assert first_status["message"] == "Initializing"

    def test_db_commit_called_on_success(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, _, _ = _make_orchestrator_with_mocked_services(num_days=2)
        asyncio.run(_collect_chunks(orch, trip, db))
        db.commit.assert_called()

    def test_persistence_persist_called_on_success(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, mock_persist, _ = _make_orchestrator_with_mocked_services(num_days=2)
        asyncio.run(_collect_chunks(orch, trip, db))
        mock_persist.persist.assert_called_once()


# ---------------------------------------------------------------------------
# TestOrchestratorErrorPaths
# ---------------------------------------------------------------------------

class TestOrchestratorErrorPaths:

    def _run_with_error(self, error: Exception, num_days: int = 2) -> tuple[list[dict], MagicMock]:
        trip = _make_trip(num_days=num_days)
        db = _make_mock_db()
        orch, mock_persist, _ = _make_orchestrator_with_mocked_services(
            num_days=num_days,
            analysis_error=error,
        )
        chunks = asyncio.run(_collect_chunks(orch, trip, db))
        return _parse_chunks(chunks), mock_persist

    def test_llm_validation_error_emits_error_chunk(self):
        parsed, _ = self._run_with_error(
            LLMValidationError("bad json", provider="mock", raw_content="{}", schema_name="X")
        )
        error_chunks = [c for c in parsed if c["type"] == "error"]
        assert len(error_chunks) == 1
        assert error_chunks[0]["code"] == "llm_validation_error"

    def test_llm_timeout_emits_error_chunk(self):
        parsed, _ = self._run_with_error(LLMTimeoutError("timeout", provider="mock"))
        error_chunks = [c for c in parsed if c["type"] == "error"]
        assert len(error_chunks) == 1
        assert error_chunks[0]["code"] == "llm_timeout"

    def test_llm_rate_limit_emits_error_chunk(self):
        parsed, _ = self._run_with_error(LLMRateLimitError("rate limited", provider="mock"))
        error_chunks = [c for c in parsed if c["type"] == "error"]
        assert len(error_chunks) == 1
        assert error_chunks[0]["code"] == "llm_rate_limit"

    def test_error_path_calls_mark_failed(self):
        _, mock_persist = self._run_with_error(LLMTimeoutError("timeout", provider="mock"))
        mock_persist.mark_failed.assert_called_once()

    def test_error_path_does_not_emit_done_chunk(self):
        parsed, _ = self._run_with_error(
            LLMValidationError("bad", provider="mock", raw_content="{}", schema_name="X")
        )
        done_chunks = [c for c in parsed if c["type"] == "done"]
        assert len(done_chunks) == 0

    def test_persistence_error_emits_error_chunk(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, mock_persist, _ = _make_orchestrator_with_mocked_services(
            num_days=2,
            persistence_error=RuntimeError("db write failed"),
        )
        chunks = asyncio.run(_collect_chunks(orch, trip, db))
        parsed = _parse_chunks(chunks)
        error_chunks = [c for c in parsed if c["type"] == "error"]
        assert len(error_chunks) == 1

    def test_error_chunk_has_non_empty_message(self):
        parsed, _ = self._run_with_error(LLMTimeoutError("LLM timed out after 30s", provider="mock"))
        error_chunk = next(c for c in parsed if c["type"] == "error")
        assert len(error_chunk["message"]) > 0


# ---------------------------------------------------------------------------
# TestOrchestratorDisconnect
# ---------------------------------------------------------------------------

class TestOrchestratorDisconnect:

    def test_generator_exit_calls_mark_failed(self):
        """GeneratorExit mid-stream must call mark_failed on the trip."""
        trip = _make_trip(num_days=3)
        db = _make_mock_db()
        orch, mock_persist, _ = _make_orchestrator_with_mocked_services(num_days=3)

        async def _run_disconnect():
            gen = orch.generate(trip, db)
            try:
                await gen.__anext__()
            finally:
                await gen.aclose()

        asyncio.run(_run_disconnect())
        mock_persist.mark_failed.assert_called_once()

    def test_generator_exit_failure_reason_contains_phase(self):
        """mark_failed is called with a reason that includes phase/disconnect info."""
        trip = _make_trip(num_days=3)
        db = _make_mock_db()
        orch, mock_persist, _ = _make_orchestrator_with_mocked_services(num_days=3)

        async def _run_disconnect():
            gen = orch.generate(trip, db)
            try:
                await gen.__anext__()
            finally:
                await gen.aclose()

        asyncio.run(_run_disconnect())
        call_kwargs = mock_persist.mark_failed.call_args.kwargs
        reason = call_kwargs.get("reason", "")
        assert any(kw in reason.lower() for kw in ("context", "disconnect", "phase", "client")), (
            f"Expected reason to contain disconnect/phase info, got: {reason!r}"
        )

    def test_generator_exit_no_done_chunk_collected(self):
        """When the client disconnects early, no DoneChunk should have been yielded."""
        trip = _make_trip(num_days=3)
        db = _make_mock_db()
        orch, mock_persist, _ = _make_orchestrator_with_mocked_services(num_days=3)
        collected: list[str] = []

        async def _run_disconnect():
            gen = orch.generate(trip, db)
            try:
                chunk = await gen.__anext__()
                collected.append(chunk)
            finally:
                await gen.aclose()

        asyncio.run(_run_disconnect())
        parsed = _parse_chunks(collected)
        done_chunks = [c for c in parsed if c["type"] == "done"]
        assert len(done_chunks) == 0


# ---------------------------------------------------------------------------
# TestOrchestratorMetadata
# ---------------------------------------------------------------------------

class TestOrchestratorMetadata:

    def test_generation_meta_contains_all_required_keys(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, mock_persist, _ = _make_orchestrator_with_mocked_services(num_days=2)
        asyncio.run(_collect_chunks(orch, trip, db))

        call_kwargs = mock_persist.persist.call_args.kwargs
        meta = call_kwargs["generation_meta"]

        required_keys = {
            "started_at", "completed_at", "duration_ms", "model",
            "trip_analysis_prompt", "day_strategy_prompt", "itinerary_prompt",
            "pipeline_version", "generation_status",
        }
        missing = required_keys - set(meta.keys())
        assert not missing, f"generation_meta is missing required keys: {missing}"

    def test_generation_meta_pipeline_version_is_8B(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, mock_persist, _ = _make_orchestrator_with_mocked_services(num_days=2)
        asyncio.run(_collect_chunks(orch, trip, db))

        meta = mock_persist.persist.call_args.kwargs["generation_meta"]
        assert meta["pipeline_version"] == "8B"

    def test_generation_meta_generation_status_is_completed(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, mock_persist, _ = _make_orchestrator_with_mocked_services(num_days=2)
        asyncio.run(_collect_chunks(orch, trip, db))

        meta = mock_persist.persist.call_args.kwargs["generation_meta"]
        assert meta["generation_status"] == "completed"

    def test_generation_meta_started_at_is_iso_string(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, mock_persist, _ = _make_orchestrator_with_mocked_services(num_days=2)
        asyncio.run(_collect_chunks(orch, trip, db))

        meta = mock_persist.persist.call_args.kwargs["generation_meta"]
        datetime.fromisoformat(meta["started_at"])  # Should not raise

    def test_generation_meta_duration_ms_is_non_negative(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        orch, mock_persist, _ = _make_orchestrator_with_mocked_services(num_days=2)
        asyncio.run(_collect_chunks(orch, trip, db))

        meta = mock_persist.persist.call_args.kwargs["generation_meta"]
        assert meta["duration_ms"] >= 0


# ---------------------------------------------------------------------------
# TestContextBuilderDelegation
# ---------------------------------------------------------------------------

class TestContextBuilderDelegation:

    def test_context_builder_called_exactly_once(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        mock_builder = _make_mock_context_builder(num_days=2)
        orch, _, _ = _make_orchestrator_with_mocked_services(
            num_days=2,
            mock_context_builder=mock_builder,
        )
        asyncio.run(_collect_chunks(orch, trip, db))
        mock_builder.build.assert_called_once()

    def test_context_builder_called_with_trip_and_db(self):
        trip = _make_trip(num_days=2)
        db = _make_mock_db()
        mock_builder = _make_mock_context_builder(num_days=2)
        orch, _, _ = _make_orchestrator_with_mocked_services(
            num_days=2,
            mock_context_builder=mock_builder,
        )
        asyncio.run(_collect_chunks(orch, trip, db))
        call_args = mock_builder.build.call_args
        assert call_args.args[0] is trip
        assert call_args.args[1] is db
