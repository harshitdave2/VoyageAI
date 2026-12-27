"""
Unit tests for TripAnalysisService — Phase 6B.

All tests use MockLLMProvider ONLY. No real OpenAI calls.

Covers:
  TripAnalysisService.__init__()
  TripAnalysisService.build_planning_context()
  TripAnalysisService.render_prompt()
  TripAnalysisService.analyse() — happy path
  Retry logic — first fail then succeed
  Retry exhaustion — raises TripAnalysisValidationError
  LLM provider errors propagate unchanged (timeout, rate limit)
  PlanningDecisionLog populated correctly after analysis
  Metadata includes prompt_name and prompt_version
  Missing context keys raises TripAnalysisContextError
"""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal

import pytest

from services.ai.analysis.domain import (
    ActivityDensity,
    PacingStyle,
    PlanningDecision,
    PlanningDecisionLog,
    TripAnalysis,
    TripStrategy,
    TripStyle,
)
from services.ai.analysis.exceptions import (
    TripAnalysisContextError,
    TripAnalysisValidationError,
)
from services.ai.analysis.service import TripAnalysisService
from services.ai.context import PlanningContext
from services.ai.prompts.registry import create_default_registry
from services.ai.prompts.renderer import PromptRenderer
from services.ai.provider.base import (
    LLMRateLimitError,
    LLMTimeoutError,
    LLMValidationError,
)
from services.ai.provider.mock import MockLLMProvider
from services.constraints.domain import (
    AccommodationConstraint,
    BudgetConstraint,
    ConstraintSet,
    MobilityConstraint,
    PreferenceConstraint,
    TimeConstraint,
    TravelConstraint,
    build_constraint_set,
)


# ---------------------------------------------------------------------------
# Fixtures and helpers
# ---------------------------------------------------------------------------

def _make_constraint_set(
    origin: str = "Delhi",
    destination: str = "Varanasi",
    num_days: int = 4,
    num_travelers: int = 2,
    pace: str = "moderate",
    interests: tuple = ("heritage", "food"),
    dietary: tuple = ("vegetarian",),
) -> ConstraintSet:
    return build_constraint_set(
        trip_id="trip-001",
        origin_city=origin,
        destination_city=destination,
        departure_date=date(2026, 12, 15),
        num_days=num_days,
        num_travelers=num_travelers,
        time_constraint=TimeConstraint(),
        budget_constraint=BudgetConstraint(
            total_budget=Decimal("50000"),
            transport_budget=Decimal("8000"),
            accommodation_daily=Decimal("2000"),
            food_daily=Decimal("1200"),
            activities_daily=Decimal("500"),
            local_travel_daily=Decimal("300"),
            shopping_budget=Decimal("3000"),
            emergency_reserve=Decimal("2500"),
            misc_budget=Decimal("1000"),
        ),
        mobility_constraint=MobilityConstraint(),
        preference_constraint=PreferenceConstraint(
            dietary_restrictions=dietary,
            interests=interests,
            pace=pace,
        ),
        travel_constraint=TravelConstraint(
            allowed_modes=("train", "flight"),
            preferred_modes=("train",),
        ),
        accommodation_constraint=AccommodationConstraint(
            style="mid_range",
            min_rating=3.0,
            max_price_per_night=Decimal("2500"),
        ),
        violations=[],
    )


def _make_context(
    trip_id: str = "trip-001",
    origin: str = "Delhi",
    destination: str = "Varanasi",
    num_days: int = 4,
) -> PlanningContext:
    cs = _make_constraint_set(origin=origin, destination=destination, num_days=num_days)
    return PlanningContext(
        trip_id=trip_id,
        origin_city=origin,
        destination_city=destination,
        departure_date=date(2026, 12, 15),
        num_days=num_days,
        num_travelers=2,
        constraint_set=cs,
        context_version="1.0",
    )


def _make_valid_llm_json(
    trip_style: str = "cultural",
    activity_density: str = "moderate",
    pacing: str = "balanced",
    overall_confidence: float = 0.85,
) -> str:
    return json.dumps({
        "trip_style": {
            "value": trip_style,
            "confidence": 0.88,
            "reason": "Varanasi is one of India's most sacred cities with deep cultural heritage.",
        },
        "activity_density": {
            "value": activity_density,
            "confidence": 0.80,
            "reason": "4 days allows 3-4 activities per day without rushing.",
        },
        "pacing": {
            "value": pacing,
            "confidence": 0.82,
            "reason": "Moderate pace fits the traveler's stated preference.",
        },
        "hotel_zone_strategy": {
            "value": "Assi Ghat or Dashashwamedh area",
            "confidence": 0.90,
            "reason": "Walking distance to major ghats and temples.",
        },
        "transport_strategy": {
            "value": "cycle-rickshaw + walking for ghats, auto for distant sites",
            "confidence": 0.85,
            "reason": "Narrow lanes require small vehicles; walking is best near ghats.",
        },
        "food_strategy": {
            "value": "vegetarian street food + mid-range thali restaurants",
            "confidence": 0.92,
            "reason": "Vegetarian is universally available; great street food scene.",
        },
        "priority_categories": {
            "value": "heritage, religious, food",
            "confidence": 0.87,
            "reason": "Interests are heritage and food; Varanasi excels at both.",
        },
        "overall_confidence": overall_confidence,
        "planning_notes": "Avoid Holi and major festivals unless deliberately planned; ghats get very crowded.",
    })


def _make_service(
    provider: MockLLMProvider | None = None,
    max_retries: int = 2,
) -> TripAnalysisService:
    if provider is None:
        provider = MockLLMProvider()
    return TripAnalysisService(
        provider=provider,
        renderer=PromptRenderer(),
        registry=create_default_registry(),
        max_retries=max_retries,
    )


# ---------------------------------------------------------------------------
# Test: build_planning_context()
# ---------------------------------------------------------------------------

class TestBuildPlanningContext:
    def test_returns_dict(self):
        svc = _make_service()
        ctx = _make_context()
        result = svc.build_planning_context(ctx)
        assert isinstance(result, dict)

    def test_includes_required_keys(self):
        svc = _make_service()
        ctx = _make_context()
        result = svc.build_planning_context(ctx)
        required_keys = [
            "origin_city", "destination_city", "num_days", "num_travelers",
            "departure_date", "budget_summary", "transport_summary",
            "dietary_restrictions", "pace", "interests",
            "accommodation_style", "requires_wheelchair_access",
            "direct_only", "violation_count", "is_valid_constraints",
        ]
        for key in required_keys:
            assert key in result, f"Missing key: {key}"

    def test_trip_identity_correct(self):
        svc = _make_service()
        ctx = _make_context(origin="Mumbai", destination="Goa", num_days=5)
        result = svc.build_planning_context(ctx)
        assert result["origin_city"] == "Mumbai"
        assert result["destination_city"] == "Goa"
        assert result["num_days"] == 5

    def test_invalid_registry_raises_context_error(self):
        from services.ai.prompts.registry import PromptRegistry
        empty_registry = PromptRegistry()  # no prompts registered
        svc = TripAnalysisService(
            provider=MockLLMProvider(),
            renderer=PromptRenderer(),
            registry=empty_registry,
        )
        ctx = _make_context()
        with pytest.raises(TripAnalysisContextError):
            svc.build_planning_context(ctx)


# ---------------------------------------------------------------------------
# Test: render_prompt()
# ---------------------------------------------------------------------------

class TestRenderPrompt:
    def test_render_returns_non_empty_string(self):
        svc = _make_service()
        ctx = _make_context()
        template_ctx = svc.build_planning_context(ctx)
        result = svc.render_prompt(template_ctx)
        assert isinstance(result, str)
        assert len(result) > 100

    def test_render_includes_destination(self):
        svc = _make_service()
        ctx = _make_context(destination="Varanasi")
        template_ctx = svc.build_planning_context(ctx)
        result = svc.render_prompt(template_ctx)
        assert "Varanasi" in result

    def test_render_includes_all_decision_targets(self):
        svc = _make_service()
        ctx = _make_context()
        template_ctx = svc.build_planning_context(ctx)
        result = svc.render_prompt(template_ctx)
        # All 7 decision targets must appear in the rendered prompt
        assert "trip_style" in result
        assert "activity_density" in result
        assert "pacing" in result
        assert "hotel_zone_strategy" in result
        assert "transport_strategy" in result
        assert "food_strategy" in result
        assert "priority_categories" in result

    def test_render_includes_budget_info(self):
        svc = _make_service()
        ctx = _make_context()
        template_ctx = svc.build_planning_context(ctx)
        result = svc.render_prompt(template_ctx)
        assert "BUDGET" in result or "budget" in result.lower()

    def test_render_includes_transport_info(self):
        svc = _make_service()
        ctx = _make_context()
        template_ctx = svc.build_planning_context(ctx)
        result = svc.render_prompt(template_ctx)
        assert "TRANSPORT" in result or "transport" in result.lower()


# ---------------------------------------------------------------------------
# Test: analyse() — happy path
# ---------------------------------------------------------------------------

class TestAnalyseHappyPath:
    @pytest.mark.asyncio
    async def test_returns_trip_analysis_and_log(self):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json())
        svc = _make_service(provider=mock)
        ctx = _make_context()

        analysis, log = await svc.analyse(ctx)

        assert isinstance(analysis, TripAnalysis)
        assert isinstance(log, PlanningDecisionLog)

    @pytest.mark.asyncio
    async def test_analysis_has_correct_cities(self):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json())
        svc = _make_service(provider=mock)
        ctx = _make_context(origin="Delhi", destination="Varanasi")

        analysis, _ = await svc.analyse(ctx)

        assert analysis.origin_city == "Delhi"
        assert analysis.destination_city == "Varanasi"

    @pytest.mark.asyncio
    async def test_analysis_trip_id_copied(self):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json())
        svc = _make_service(provider=mock)
        ctx = _make_context(trip_id="trip-xyz")

        analysis, _ = await svc.analyse(ctx)

        assert analysis.trip_id == "trip-xyz"

    @pytest.mark.asyncio
    async def test_analysis_overall_confidence_from_llm(self):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json(overall_confidence=0.91))
        svc = _make_service(provider=mock)

        analysis, _ = await svc.analyse(_make_context())

        assert analysis.overall_confidence == pytest.approx(0.91)

    @pytest.mark.asyncio
    async def test_analysis_strategy_has_correct_trip_style(self):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json(trip_style="cultural"))
        svc = _make_service(provider=mock)

        analysis, _ = await svc.analyse(_make_context())

        assert analysis.strategy.trip_style.value == "cultural"

    @pytest.mark.asyncio
    async def test_analysis_strategy_has_correct_activity_density(self):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json(activity_density="dense"))
        svc = _make_service(provider=mock)

        analysis, _ = await svc.analyse(_make_context())

        assert analysis.strategy.activity_density.value == "dense"

    @pytest.mark.asyncio
    async def test_analysis_strategy_has_correct_pacing(self):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json(pacing="intensive"))
        svc = _make_service(provider=mock)

        analysis, _ = await svc.analyse(_make_context())

        assert analysis.strategy.pacing.value == "intensive"

    @pytest.mark.asyncio
    async def test_analysis_metadata_contains_prompt_info(self):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json())
        svc = _make_service(provider=mock)

        analysis, _ = await svc.analyse(_make_context())

        assert "prompt_name" in analysis.metadata
        assert analysis.metadata["prompt_name"] == "trip_analysis"
        assert analysis.metadata["prompt_version"] == "1.1.0"

    @pytest.mark.asyncio
    async def test_planning_notes_preserved(self):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json())
        svc = _make_service(provider=mock)

        analysis, _ = await svc.analyse(_make_context())

        assert analysis.planning_notes is not None
        assert len(analysis.planning_notes) > 0

    @pytest.mark.asyncio
    async def test_mock_provider_called_once_on_success(self):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json())
        svc = _make_service(provider=mock)

        await svc.analyse(_make_context())

        assert mock.call_count == 1

    @pytest.mark.asyncio
    async def test_log_has_seven_entries(self):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json())
        svc = _make_service(provider=mock)

        _, log = await svc.analyse(_make_context())

        assert log.entry_count == 7

    @pytest.mark.asyncio
    async def test_log_retry_count_zero_on_success(self):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json())
        svc = _make_service(provider=mock)

        _, log = await svc.analyse(_make_context())

        assert log.retry_count == 0

    @pytest.mark.asyncio
    async def test_log_analysis_id_matches_analysis(self):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json())
        svc = _make_service(provider=mock)

        analysis, log = await svc.analyse(_make_context())

        assert log.analysis_id == analysis.analysis_id

    @pytest.mark.asyncio
    async def test_log_latency_ms_set(self):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json())
        svc = _make_service(provider=mock)

        _, log = await svc.analyse(_make_context())

        assert log.latency_ms is not None
        assert log.latency_ms >= 0


# ---------------------------------------------------------------------------
# Test: retry logic
# ---------------------------------------------------------------------------

class TestRetryLogic:
    @pytest.mark.asyncio
    async def test_first_fail_then_succeed(self):
        """First call returns invalid JSON; second returns valid JSON."""
        mock = MockLLMProvider()
        mock.add_response("not valid json at all")          # attempt 1: fails
        mock.add_response(_make_valid_llm_json())           # attempt 2: succeeds
        svc = _make_service(provider=mock, max_retries=2)

        analysis, log = await svc.analyse(_make_context())

        assert isinstance(analysis, TripAnalysis)
        assert mock.call_count == 2
        assert log.retry_count == 1

    @pytest.mark.asyncio
    async def test_all_retries_exhausted_raises(self):
        """Both attempts return invalid JSON — should raise TripAnalysisValidationError."""
        mock = MockLLMProvider()
        mock.add_response("bad response 1")
        mock.add_response("bad response 2")
        svc = _make_service(provider=mock, max_retries=2)

        with pytest.raises(TripAnalysisValidationError) as exc_info:
            await svc.analyse(_make_context())

        err = exc_info.value
        assert err.attempts == 2
        assert mock.call_count == 2

    @pytest.mark.asyncio
    async def test_validation_error_message_contains_attempts(self):
        mock = MockLLMProvider()
        mock.add_response("{}")  # Valid JSON but wrong schema
        mock.add_response("{}")
        svc = _make_service(provider=mock, max_retries=2)

        with pytest.raises(TripAnalysisValidationError) as exc_info:
            await svc.analyse(_make_context())

        assert "2" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_trip_id_in_validation_error(self):
        mock = MockLLMProvider()
        mock.add_response("bad")
        mock.add_response("bad")
        svc = _make_service(provider=mock, max_retries=2)
        ctx = _make_context(trip_id="my-trip")

        with pytest.raises(TripAnalysisValidationError) as exc_info:
            await svc.analyse(ctx)

        assert exc_info.value.trip_id == "my-trip"

    @pytest.mark.asyncio
    async def test_max_retries_one_calls_once(self):
        """With max_retries=1, there is only one attempt."""
        mock = MockLLMProvider()
        mock.add_response("bad")
        svc = _make_service(provider=mock, max_retries=1)

        with pytest.raises(TripAnalysisValidationError) as exc_info:
            await svc.analyse(_make_context())

        assert mock.call_count == 1
        assert exc_info.value.attempts == 1


# ---------------------------------------------------------------------------
# Test: provider error propagation
# ---------------------------------------------------------------------------

class TestProviderErrorPropagation:
    @pytest.mark.asyncio
    async def test_timeout_error_propagates(self):
        mock = MockLLMProvider()
        mock.set_next_error(LLMTimeoutError("Timeout", provider="mock", timeout_seconds=30.0))
        svc = _make_service(provider=mock)

        with pytest.raises(LLMTimeoutError):
            await svc.analyse(_make_context())

    @pytest.mark.asyncio
    async def test_rate_limit_error_propagates(self):
        mock = MockLLMProvider()
        mock.set_next_error(LLMRateLimitError("Rate limited", provider="mock"))
        svc = _make_service(provider=mock)

        with pytest.raises(LLMRateLimitError):
            await svc.analyse(_make_context())

    @pytest.mark.asyncio
    async def test_timeout_does_not_retry(self):
        """Timeout errors should NOT trigger retry logic."""
        mock = MockLLMProvider()
        mock.set_next_error(LLMTimeoutError("Timeout", provider="mock"))
        svc = _make_service(provider=mock, max_retries=2)

        with pytest.raises(LLMTimeoutError):
            await svc.analyse(_make_context())

        # Should have made exactly 1 call (no retry on timeout)
        assert mock.call_count == 1


# ---------------------------------------------------------------------------
# Test: context error
# ---------------------------------------------------------------------------

class TestContextError:
    def test_missing_registry_raises_context_error(self):
        from services.ai.prompts.registry import PromptRegistry
        empty = PromptRegistry()
        svc = TripAnalysisService(
            provider=MockLLMProvider(),
            renderer=PromptRenderer(),
            registry=empty,
        )
        with pytest.raises(TripAnalysisContextError):
            svc.build_planning_context(_make_context())


# ---------------------------------------------------------------------------
# Test: all trip styles round-trip through service
# ---------------------------------------------------------------------------

class TestAllTripStyles:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("style", ["adventure", "cultural", "relaxed", "mixed", "business"])
    async def test_all_trip_styles(self, style: str):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json(trip_style=style))
        svc = _make_service(provider=mock)

        analysis, _ = await svc.analyse(_make_context())

        assert analysis.strategy.trip_style.value == style


# ---------------------------------------------------------------------------
# Test: all pacing styles round-trip through service
# ---------------------------------------------------------------------------

class TestAllPacingStyles:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("pacing", ["leisurely", "balanced", "intensive"])
    async def test_all_pacing_styles(self, pacing: str):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json(pacing=pacing))
        svc = _make_service(provider=mock)

        analysis, _ = await svc.analyse(_make_context())

        assert analysis.strategy.pacing.value == pacing


# ---------------------------------------------------------------------------
# Test: all activity densities round-trip through service
# ---------------------------------------------------------------------------

class TestAllActivityDensities:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("density", ["sparse", "moderate", "dense"])
    async def test_all_densities(self, density: str):
        mock = MockLLMProvider()
        mock.add_response(_make_valid_llm_json(activity_density=density))
        svc = _make_service(provider=mock)

        analysis, _ = await svc.analyse(_make_context())

        assert analysis.strategy.activity_density.value == density


# ---------------------------------------------------------------------------
# Test: planning notes
# ---------------------------------------------------------------------------

class TestPlanningNotes:
    @pytest.mark.asyncio
    async def test_planning_notes_none_when_null(self):
        data = json.loads(_make_valid_llm_json())
        data["planning_notes"] = None
        mock = MockLLMProvider()
        mock.add_response(json.dumps(data))
        svc = _make_service(provider=mock)

        analysis, _ = await svc.analyse(_make_context())

        assert analysis.planning_notes is None

    @pytest.mark.asyncio
    async def test_planning_notes_preserved_when_set(self):
        data = json.loads(_make_valid_llm_json())
        data["planning_notes"] = "Avoid monsoon season."
        mock = MockLLMProvider()
        mock.add_response(json.dumps(data))
        svc = _make_service(provider=mock)

        analysis, _ = await svc.analyse(_make_context())

        assert analysis.planning_notes == "Avoid monsoon season."
