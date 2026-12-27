"""
Unit tests for DayStrategyService — Phase 6C.

Uses MockLLMProvider exclusively — zero real API calls.

Covers:
  DayStrategyService.build_strategy_context()
    - returns dict with analysis decisions + context fields
    - adds activities_total and activities_daily_avg
    - raises DayStrategyContextError when registry entry not found

  DayStrategyService.render_prompt()
    - returns non-empty string
    - includes destination and analysis fields

  DayStrategyService._compute_budget_amounts()
    - weight-based deterministic allocation
    - equal distribution when all weights are zero
    - sums to activities_total (within rounding)
    - zero total returns zeros

  DayStrategyService.plan() — happy path
    - returns (TripDayPlan, DayStrategyLog)
    - plan has correct num_days
    - each DayStrategy has numeric budget_target_amount
    - budget amounts are deterministic (not LLM-generated)
    - log has correct entry count and plan_id

  DayStrategyService.plan() — retry logic
    - first fail then succeed → retry_count == 1
    - all retries exhausted → DayStrategyValidationError
    - LLMTimeoutError propagates unchanged (no retry)
    - LLMRateLimitError propagates unchanged

  Varying trip lengths: 1, 3, 5, 7 days
  All DayTheme and DayIntensity enum values accepted
"""

from __future__ import annotations

import json
from decimal import Decimal

import pytest

from services.ai.analysis.domain import (
    ActivityDensity,
    PacingStyle,
    PlanningDecision,
    TripAnalysis,
    TripStrategy,
    TripStyle,
)
from services.ai.context import PlanningContext
from services.ai.day_strategy.domain import DayIntensity, DayTheme
from services.ai.day_strategy.exceptions import (
    DayStrategyContextError,
    DayStrategyValidationError,
)
from services.ai.day_strategy.service import DayStrategyService
from services.ai.prompts.registry import create_default_registry
from services.ai.prompts.renderer import PromptRenderer
from services.ai.provider.base import LLMRateLimitError, LLMTimeoutError, LLMValidationError
from services.ai.provider.mock import MockLLMProvider


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_decision(
    value: str,
    confidence: float = 0.85,
    reason: str = "Test reason.",
) -> PlanningDecision:
    return PlanningDecision(value=value, confidence=confidence, reason=reason)


def _make_analysis(
    destination: str = "Goa",
    origin: str = "Mumbai",
    trip_id: str = "trip-001",
    trip_style: str = "cultural",
    activity_density: str = "moderate",
    pacing: str = "balanced",
    overall_confidence: float = 0.87,
) -> TripAnalysis:
    strategy = TripStrategy(
        trip_style=_make_decision(trip_style),
        activity_density=_make_decision(activity_density),
        pacing=_make_decision(pacing),
        hotel_zone_strategy=_make_decision("city-centre"),
        transport_strategy=_make_decision("auto-rickshaw"),
        food_strategy=_make_decision("mid-range restaurants"),
        priority_categories=_make_decision("heritage, beaches, food"),
    )
    return TripAnalysis(
        trip_id=trip_id,
        destination_city=destination,
        origin_city=origin,
        strategy=strategy,
        overall_confidence=overall_confidence,
        planning_notes=None,
    )


class _FakeConstraintSet:
    """Minimal ConstraintSet stub for unit tests."""
    class _Pref:
        dietary_restrictions = ("vegetarian",)
        interests = ("heritage", "beaches")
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

    preference_constraint   = _Pref()
    mobility_constraint     = _Mob()
    travel_constraint       = _Travel()
    budget_constraint       = _Budget()
    accommodation_constraint = _Accommodation()
    is_valid                = True
    violation_count         = 0


def _make_context(
    num_days: int = 3,
    trip_id: str = "trip-001",
) -> PlanningContext:
    from datetime import date
    return PlanningContext(
        trip_id=trip_id,
        origin_city="Mumbai",
        destination_city="Goa",
        departure_date=date(2026, 12, 1),
        num_days=num_days,
        num_travelers=2,
        constraint_set=_FakeConstraintSet(),
    )


def _valid_llm_response(num_days: int = 3) -> str:
    """Produce a valid DayStrategyResponse JSON for a given number of days."""
    theme_cycle = ["arrival", "exploration", "departure"]
    intensity_cycle = ["light", "moderate", "light"]
    weight_cycle = [0.4, 1.2, 0.4]

    days = []
    for i in range(num_days):
        days.append({
            "day_number":       i + 1,
            "theme":            theme_cycle[i % len(theme_cycle)],
            "intensity":        intensity_cycle[i % len(intensity_cycle)],
            "focus_categories": ["heritage", "beaches"],
            "budget_weight":    weight_cycle[i % len(weight_cycle)],
            "confidence":       0.85,
            "reason":           f"Day {i + 1} strategic choice.",
        })
    return json.dumps({
        "days": days,
        "overall_confidence": 0.85,
        "planning_notes": "Great destination for winter travel.",
    })


def _make_service(mock: MockLLMProvider | None = None) -> DayStrategyService:
    return DayStrategyService(
        provider=mock or MockLLMProvider(),
        renderer=PromptRenderer(),
        registry=create_default_registry(),
    )


# ---------------------------------------------------------------------------
# build_strategy_context
# ---------------------------------------------------------------------------

class TestBuildStrategyContext:
    def test_returns_dict(self):
        svc = _make_service()
        analysis = _make_analysis()
        context = _make_context()
        result = svc.build_strategy_context(analysis, context)
        assert isinstance(result, dict)

    def test_includes_analysis_decisions(self):
        svc = _make_service()
        analysis = _make_analysis(trip_style="cultural", pacing="balanced")
        context = _make_context()
        result = svc.build_strategy_context(analysis, context)
        assert result["trip_style"] == "cultural"
        assert result["pacing"] == "balanced"

    def test_includes_activity_density_reason(self):
        svc = _make_service()
        analysis = _make_analysis()
        context = _make_context()
        result = svc.build_strategy_context(analysis, context)
        assert "activity_density_reason" in result
        assert result["activity_density_reason"] == "Test reason."

    def test_includes_activities_total(self):
        svc = _make_service()
        result = svc.build_strategy_context(_make_analysis(), _make_context())
        assert "activities_total" in result

    def test_includes_activities_daily_avg(self):
        svc = _make_service()
        result = svc.build_strategy_context(_make_analysis(), _make_context())
        assert "activities_daily_avg" in result

    def test_activities_total_is_string(self):
        """Template context values must be strings for Jinja2 rendering."""
        svc = _make_service()
        result = svc.build_strategy_context(_make_analysis(), _make_context())
        # activities_total should be a formatted string
        assert isinstance(result["activities_total"], str)

    def test_includes_constraint_fields(self):
        svc = _make_service()
        result = svc.build_strategy_context(_make_analysis(), _make_context())
        assert "requires_wheelchair_access" in result
        assert "direct_only" in result

    def test_missing_registry_raises_context_error(self):
        from services.ai.prompts.registry import PromptRegistry
        empty_registry = PromptRegistry()
        svc = DayStrategyService(
            provider=MockLLMProvider(),
            renderer=PromptRenderer(),
            registry=empty_registry,
        )
        with pytest.raises(DayStrategyContextError):
            svc.build_strategy_context(_make_analysis(), _make_context())

    def test_no_budget_target_string_in_context(self):
        """The context must not contain any budget_target string keys."""
        svc = _make_service()
        result = svc.build_strategy_context(_make_analysis(), _make_context())
        assert "budget_target" not in result
        assert "food_daily" not in result
        assert "local_travel_daily" not in result


# ---------------------------------------------------------------------------
# render_prompt
# ---------------------------------------------------------------------------

class TestRenderPrompt:
    def _ctx(self) -> dict:
        svc = _make_service()
        return svc.build_strategy_context(_make_analysis(), _make_context())

    def test_render_returns_non_empty_string(self):
        svc = _make_service()
        result = svc.render_prompt(self._ctx())
        assert isinstance(result, str)
        assert len(result) > 100

    def test_render_includes_destination(self):
        svc = _make_service()
        result = svc.render_prompt(self._ctx())
        assert "Goa" in result

    def test_render_includes_trip_style(self):
        svc = _make_service()
        result = svc.render_prompt(self._ctx())
        assert "cultural" in result

    def test_render_includes_budget_weight_instruction(self):
        svc = _make_service()
        result = svc.render_prompt(self._ctx())
        assert "budget_weight" in result

    def test_render_includes_num_days(self):
        svc = _make_service()
        result = svc.render_prompt(self._ctx())
        assert "3" in result  # num_days

    def test_render_no_currency_in_schema_section(self):
        """The JSON schema section must not have budget_target string fields."""
        svc = _make_service()
        result = svc.render_prompt(self._ctx())
        # budget_weight must appear in schema definition
        assert "budget_weight" in result
        # budget_target (old string field) should not be in schema definition
        assert '"budget_target"' not in result


# ---------------------------------------------------------------------------
# _compute_budget_amounts
# ---------------------------------------------------------------------------

class TestComputeBudgetAmounts:
    def _payloads(self, weights: list[float]):
        from schemas.day_strategy import DayStrategyPayload
        return [
            DayStrategyPayload(
                day_number=i + 1,
                theme="exploration",
                intensity="moderate",
                focus_categories=["heritage"],
                budget_weight=w,
                confidence=0.8,
                reason="test",
            )
            for i, w in enumerate(weights)
        ]

    def test_proportional_allocation(self):
        svc = _make_service()
        payloads = self._payloads([1.0, 1.0, 1.0])  # equal weights
        total = Decimal("3000")
        result = svc._compute_budget_amounts(payloads, total)
        for amount in result.values():
            assert amount == pytest.approx(Decimal("1000"), abs=Decimal("0.02"))

    def test_weighted_allocation_arrival_lighter(self):
        svc = _make_service()
        payloads = self._payloads([0.4, 1.2, 0.4])  # arrival lighter
        total = Decimal("2000")
        result = svc._compute_budget_amounts(payloads, total)
        # Middle day (weight 1.2) should get more than arrival/departure (weight 0.4)
        assert result[2] > result[1]
        assert result[2] > result[3]

    def test_sums_close_to_total(self):
        svc = _make_service()
        payloads = self._payloads([0.4, 1.0, 1.5, 0.4])
        total = Decimal("5000")
        result = svc._compute_budget_amounts(payloads, total)
        total_allocated = sum(result.values())
        # Allow ±1 INR for rounding
        assert abs(total_allocated - total) <= Decimal("1")

    def test_all_zero_weights_equal_distribution(self):
        svc = _make_service()
        payloads = self._payloads([0.0, 0.0, 0.0])
        total = Decimal("3000")
        result = svc._compute_budget_amounts(payloads, total)
        for amount in result.values():
            assert amount == pytest.approx(Decimal("1000"), abs=Decimal("0.02"))

    def test_zero_total_returns_zeros(self):
        svc = _make_service()
        payloads = self._payloads([1.0, 1.0, 1.0])
        result = svc._compute_budget_amounts(payloads, Decimal("0"))
        for amount in result.values():
            assert amount == Decimal("0")

    def test_empty_payloads_returns_empty(self):
        svc = _make_service()
        result = svc._compute_budget_amounts([], Decimal("5000"))
        assert result == {}

    def test_result_keys_are_day_numbers(self):
        svc = _make_service()
        payloads = self._payloads([0.5, 1.0, 1.5])
        result = svc._compute_budget_amounts(payloads, Decimal("3000"))
        assert set(result.keys()) == {1, 2, 3}

    def test_amounts_are_decimals(self):
        svc = _make_service()
        payloads = self._payloads([1.0])
        result = svc._compute_budget_amounts(payloads, Decimal("2000"))
        assert isinstance(result[1], Decimal)


# ---------------------------------------------------------------------------
# Happy path — plan()
# ---------------------------------------------------------------------------

class TestPlanHappyPath:
    @pytest.fixture
    def mock(self):
        m = MockLLMProvider()
        m.add_response(_valid_llm_response(num_days=3))
        return m

    @pytest.fixture
    def plan_result(self, mock):
        import asyncio
        svc = _make_service(mock)
        return asyncio.run(
            svc.plan(_make_analysis(), _make_context(num_days=3))
        )

    def test_returns_tuple(self, plan_result):
        plan, log = plan_result
        from services.ai.day_strategy.domain import TripDayPlan, DayStrategyLog
        assert isinstance(plan, TripDayPlan)
        assert isinstance(log, DayStrategyLog)

    def test_plan_has_correct_num_days(self, plan_result):
        plan, _ = plan_result
        assert plan.num_days == 3
        assert len(plan.days) == 3

    def test_plan_destination_set(self, plan_result):
        plan, _ = plan_result
        assert plan.destination_city == "Goa"

    def test_plan_trip_id_set(self, plan_result):
        plan, _ = plan_result
        assert plan.trip_id == "trip-001"

    def test_plan_overall_confidence_set(self, plan_result):
        plan, _ = plan_result
        assert 0.0 <= plan.overall_confidence <= 1.0

    def test_each_day_has_numeric_budget_amount(self, plan_result):
        plan, _ = plan_result
        for day in plan.days:
            assert isinstance(day.budget_target_amount, Decimal)
            assert day.budget_target_amount >= Decimal("0")

    def test_each_day_has_budget_weight(self, plan_result):
        plan, _ = plan_result
        for day in plan.days:
            assert 0.0 <= day.budget_weight <= 2.0

    def test_no_free_text_budget_strings_on_days(self, plan_result):
        """budget_target_display is a property — not a stored string from LLM."""
        plan, _ = plan_result
        for day in plan.days:
            # budget_target_display should contain '₹' (it's a property, not stored)
            assert "₹" in day.budget_target_display
            assert not hasattr(day, "budget_target")  # old field must not exist

    def test_log_entry_count_equals_num_days(self, plan_result):
        _, log = plan_result
        assert log.entry_count == 3

    def test_log_plan_id_matches_plan(self, plan_result):
        plan, log = plan_result
        assert log.plan_id == plan.plan_id

    def test_log_retry_count_zero_on_success(self, plan_result):
        _, log = plan_result
        assert log.retry_count == 0

    def test_log_latency_ms_set(self, plan_result):
        _, log = plan_result
        assert log.latency_ms is not None
        assert log.latency_ms >= 0

    def test_mock_called_once_on_success(self, mock, plan_result):
        assert mock.call_count == 1

    def test_days_ordered_by_day_number(self, plan_result):
        plan, _ = plan_result
        nums = [d.day_number for d in plan.days]
        assert nums == sorted(nums)

    def test_metadata_contains_prompt_info(self, plan_result):
        plan, _ = plan_result
        assert plan.metadata.get("prompt_name") == "day_strategy"
        assert plan.metadata.get("prompt_version") == "1.1.0"

    def test_planning_notes_preserved(self, plan_result):
        plan, _ = plan_result
        assert plan.planning_notes == "Great destination for winter travel."


# ---------------------------------------------------------------------------
# Budget amount determinism
# ---------------------------------------------------------------------------

class TestBudgetAmountDeterminism:
    def test_same_weights_same_amounts_on_repeat_call(self):
        """Given identical LLM responses, budget amounts must be identical."""
        import asyncio
        response_json = _valid_llm_response(num_days=3)
        analysis = _make_analysis()
        context = _make_context(num_days=3)

        mock1 = MockLLMProvider()
        mock1.add_response(response_json)
        svc1 = _make_service(mock1)
        plan1, _ = asyncio.run(
            svc1.plan(analysis, context)
        )

        mock2 = MockLLMProvider()
        mock2.add_response(response_json)
        svc2 = _make_service(mock2)
        plan2, _ = asyncio.run(
            svc2.plan(analysis, context)
        )

        for d1, d2 in zip(plan1.days, plan2.days):
            assert d1.budget_target_amount == d2.budget_target_amount

    def test_different_weights_different_amounts(self):
        """A heavier-weighted day gets proportionally more budget via weight-based allocation."""
        from schemas.day_strategy import DayStrategyPayload
        svc = _make_service()
        payloads = [
            DayStrategyPayload(
                day_number=1, theme="arrival", intensity="light",
                focus_categories=["food"], budget_weight=0.3,
                confidence=0.8, reason="r",
            ),
            DayStrategyPayload(
                day_number=2, theme="exploration", intensity="full",
                focus_categories=["heritage"], budget_weight=1.7,
                confidence=0.9, reason="r",
            ),
            DayStrategyPayload(
                day_number=3, theme="departure", intensity="light",
                focus_categories=["food"], budget_weight=0.3,
                confidence=0.8, reason="r",
            ),
        ]
        total = Decimal("10000")
        result = svc._compute_budget_amounts(payloads, total)
        # Day 2 (weight 1.7) must get more budget than days 1 and 3 (weight 0.3)
        assert result[2] > result[1]
        assert result[2] > result[3]


# ---------------------------------------------------------------------------
# Retry logic
# ---------------------------------------------------------------------------

class TestRetryLogic:
    def test_first_fail_then_succeed(self):
        import asyncio
        mock = MockLLMProvider()
        mock.set_next_error(LLMValidationError(
            "bad JSON", provider="mock", raw_content="{bad}", schema_name="DayStrategyResponse"
        ))
        mock.add_response(_valid_llm_response(num_days=3))
        svc = _make_service(mock)
        plan, log = asyncio.run(
            svc.plan(_make_analysis(), _make_context(num_days=3))
        )
        assert log.retry_count == 1
        assert mock.call_count == 2

    def test_all_retries_exhausted_raises(self):
        import asyncio
        mock = MockLLMProvider(default_response="{invalid}")
        svc = DayStrategyService(
            provider=mock,
            renderer=PromptRenderer(),
            registry=create_default_registry(),
            max_retries=2,
        )
        with pytest.raises(DayStrategyValidationError) as exc_info:
            asyncio.run(
                svc.plan(_make_analysis(), _make_context(num_days=3))
            )
        assert "2 attempt" in str(exc_info.value)

    def test_validation_error_contains_trip_id(self):
        import asyncio
        mock = MockLLMProvider(default_response="{invalid}")
        svc = DayStrategyService(
            provider=mock,
            renderer=PromptRenderer(),
            registry=create_default_registry(),
            max_retries=1,
        )
        with pytest.raises(DayStrategyValidationError) as exc_info:
            asyncio.run(
                svc.plan(_make_analysis(), _make_context(trip_id="trip-xyz"))
            )
        assert exc_info.value.trip_id == "trip-xyz"

    def test_max_retries_one_calls_once(self):
        import asyncio
        mock = MockLLMProvider(default_response="{invalid}")
        svc = DayStrategyService(
            provider=mock,
            renderer=PromptRenderer(),
            registry=create_default_registry(),
            max_retries=1,
        )
        with pytest.raises(DayStrategyValidationError):
            asyncio.run(
                svc.plan(_make_analysis(), _make_context())
            )
        assert mock.call_count == 1


# ---------------------------------------------------------------------------
# Provider error propagation
# ---------------------------------------------------------------------------

class TestProviderErrorPropagation:
    def test_timeout_error_propagates(self):
        import asyncio
        mock = MockLLMProvider()
        mock.set_next_error(LLMTimeoutError("timeout", provider="mock"))
        svc = _make_service(mock)
        with pytest.raises(LLMTimeoutError):
            asyncio.run(
                svc.plan(_make_analysis(), _make_context())
            )

    def test_rate_limit_error_propagates(self):
        import asyncio
        mock = MockLLMProvider()
        mock.set_next_error(LLMRateLimitError("rate limited", provider="mock"))
        svc = _make_service(mock)
        with pytest.raises(LLMRateLimitError):
            asyncio.run(
                svc.plan(_make_analysis(), _make_context())
            )

    def test_timeout_does_not_retry(self):
        import asyncio
        mock = MockLLMProvider()
        mock.set_next_error(LLMTimeoutError("timeout", provider="mock"))
        svc = _make_service(mock)
        with pytest.raises(LLMTimeoutError):
            asyncio.run(
                svc.plan(_make_analysis(), _make_context())
            )
        assert mock.call_count == 1


# ---------------------------------------------------------------------------
# Varying trip lengths
# ---------------------------------------------------------------------------

class TestVaryingTripLengths:
    @pytest.mark.parametrize("num_days", [1, 3, 5, 7])
    def test_plan_length_matches_num_days(self, num_days: int):
        import asyncio
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(num_days=num_days))
        svc = _make_service(mock)
        plan, _ = asyncio.run(
            svc.plan(_make_analysis(), _make_context(num_days=num_days))
        )
        assert plan.num_days == num_days
        assert len(plan.days) == num_days

    @pytest.mark.parametrize("num_days", [1, 3, 5, 7])
    def test_all_days_have_budget_amounts(self, num_days: int):
        import asyncio
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(num_days=num_days))
        svc = _make_service(mock)
        plan, _ = asyncio.run(
            svc.plan(_make_analysis(), _make_context(num_days=num_days))
        )
        for day in plan.days:
            assert isinstance(day.budget_target_amount, Decimal)


# ---------------------------------------------------------------------------
# All enum values
# ---------------------------------------------------------------------------

class TestAllThemeValues:
    @pytest.mark.parametrize("theme", [e.value for e in DayTheme])
    def test_theme_accepted_in_plan(self, theme: str):
        import asyncio, json as _json
        response = _json.dumps({
            "days": [
                {"day_number": 1, "theme": theme, "intensity": "moderate",
                 "focus_categories": ["heritage"], "budget_weight": 1.0,
                 "confidence": 0.85, "reason": "test"},
            ],
            "overall_confidence": 0.85,
            "planning_notes": None,
        })
        mock = MockLLMProvider()
        mock.add_response(response)
        svc = _make_service(mock)
        plan, _ = asyncio.run(
            svc.plan(_make_analysis(), _make_context(num_days=1))
        )
        assert plan.days[0].theme.value == theme


class TestAllIntensityValues:
    @pytest.mark.parametrize("intensity", [e.value for e in DayIntensity])
    def test_intensity_accepted_in_plan(self, intensity: str):
        import asyncio, json as _json
        response = _json.dumps({
            "days": [
                {"day_number": 1, "theme": "exploration", "intensity": intensity,
                 "focus_categories": ["heritage"], "budget_weight": 1.0,
                 "confidence": 0.85, "reason": "test"},
            ],
            "overall_confidence": 0.85,
            "planning_notes": None,
        })
        mock = MockLLMProvider()
        mock.add_response(response)
        svc = _make_service(mock)
        plan, _ = asyncio.run(
            svc.plan(_make_analysis(), _make_context(num_days=1))
        )
        assert plan.days[0].intensity.value == intensity


# ---------------------------------------------------------------------------
# Planning notes
# ---------------------------------------------------------------------------

class TestPlanningNotes:
    def test_planning_notes_none_when_null(self):
        import asyncio, json as _json
        response = _json.dumps({
            "days": [
                {"day_number": 1, "theme": "arrival", "intensity": "light",
                 "focus_categories": ["food"], "budget_weight": 0.4,
                 "confidence": 0.8, "reason": "r"},
            ],
            "overall_confidence": 0.8,
            "planning_notes": None,
        })
        mock = MockLLMProvider()
        mock.add_response(response)
        svc = _make_service(mock)
        plan, _ = asyncio.run(
            svc.plan(_make_analysis(), _make_context(num_days=1))
        )
        assert plan.planning_notes is None

    def test_planning_notes_preserved_when_set(self):
        import asyncio
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(num_days=3))
        svc = _make_service(mock)
        plan, _ = asyncio.run(
            svc.plan(_make_analysis(), _make_context(num_days=3))
        )
        assert plan.planning_notes == "Great destination for winter travel."
