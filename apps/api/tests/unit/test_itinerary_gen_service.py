"""
Unit tests for ItineraryGenerationService — Phase 6D.

Uses MockLLMProvider exclusively — zero real API calls.

Covers:
  ItineraryGenerationService.build_itinerary_context()
    - returns dict with required template keys
    - overlays analysis strategy fields
    - builds per-day context from TripDayPlan (no cost amounts)
    - raises ItineraryContextError when registry entry not found

  ItineraryGenerationService.render_prompt()
    - returns non-empty string
    - includes destination and analysis fields

  ItineraryGenerationService.generate() — happy path
    - returns (GeneratedItinerary, ItineraryGenerationLog)
    - itinerary has correct num_days
    - days are sorted by day_number
    - activities within each day sorted by sequence
    - frozen result (cannot mutate)

  Cost injection
    - daily_cost_activities from DayStrategy.budget_target_amount
    - hotel/food per-day from BudgetAllocation (equal split, ACCOMMODATION category)
    - no allocation → all costs = Decimal("0")
    - grand_total == sum of five category totals

  Service-level validation
    - wrong day count → ItineraryGenerationValidationError
    - wrong day_number set → ItineraryGenerationValidationError

  Retry logic
    - LLMValidationError on attempt 1, success on attempt 2
    - all retries exhausted → ItineraryGenerationValidationError
    - finish_reason="length" triggers retry
    - LLMTimeoutError propagates unchanged (no retry)
    - LLMRateLimitError propagates unchanged
    - retry_count=0 on first success, retry_count=1 after one retry

  Structural warnings (does not raise)
    - departure-day attraction after 14:00 logs warning
    - missing hotel_checkin on day 1 logs warning
    - missing hotel_checkout on last day logs warning

  Audit log
    - ItineraryGenerationLog populated correctly
    - log.itinerary_id matches itinerary
    - token fields and latency populated
    - metadata: prompt_name, prompt_version, analysis_id, plan_id

  Varying trip lengths: 1, 3, 5 days
"""

from __future__ import annotations

import asyncio
import json
from datetime import date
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
from services.ai.day_strategy.domain import DayIntensity, DayStrategy, DayTheme, TripDayPlan
from services.ai.itinerary.domain import GeneratedItinerary, ItineraryGenerationLog
from services.ai.itinerary.exceptions import (
    ItineraryContextError,
    ItineraryGenerationValidationError,
)
from services.ai.itinerary.service import ItineraryGenerationService
from services.ai.prompts.registry import PromptRegistry, create_default_registry
from services.ai.prompts.renderer import PromptRenderer
from services.ai.provider.base import LLMRateLimitError, LLMTimeoutError, LLMValidationError
from services.ai.provider.mock import MockLLMProvider


# ---------------------------------------------------------------------------
# Helpers — factory functions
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
) -> TripAnalysis:
    strategy = TripStrategy(
        trip_style=_make_decision("leisure"),
        activity_density=_make_decision("moderate"),
        pacing=_make_decision("balanced"),
        hotel_zone_strategy=_make_decision("North Goa"),
        transport_strategy=_make_decision("taxi"),
        food_strategy=_make_decision("mid-range restaurants"),
        priority_categories=_make_decision("beaches, heritage, food"),
    )
    return TripAnalysis(
        trip_id=trip_id,
        destination_city=destination,
        origin_city=origin,
        strategy=strategy,
        overall_confidence=0.87,
        planning_notes=None,
    )


class _FakeConstraintSet:
    """Minimal ConstraintSet stub — no budget allocation in base form."""

    class _Pref:
        dietary_restrictions = ("vegetarian",)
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


def _make_context(
    num_days: int = 1,
    trip_id: str = "trip-001",
    budget_allocation=None,
) -> PlanningContext:
    ctx = PlanningContext(
        trip_id=trip_id,
        origin_city="Mumbai",
        destination_city="Goa",
        departure_date=date(2026, 12, 1),
        num_days=num_days,
        num_travelers=2,
        constraint_set=_FakeConstraintSet(),
    )
    if budget_allocation is not None:
        ctx = PlanningContext(
            trip_id=trip_id,
            origin_city="Mumbai",
            destination_city="Goa",
            departure_date=date(2026, 12, 1),
            num_days=num_days,
            num_travelers=2,
            constraint_set=_FakeConstraintSet(),
            budget_allocation=budget_allocation,
        )
    return ctx


def _make_day_strategy(
    day_number: int,
    theme: DayTheme = DayTheme.EXPLORATION,
    intensity: DayIntensity = DayIntensity.MODERATE,
    budget_target_amount: Decimal = Decimal("1000.00"),
) -> DayStrategy:
    return DayStrategy(
        day_number=day_number,
        theme=theme,
        intensity=intensity,
        focus_categories=["heritage", "beaches"],
        budget_weight=1.0,
        budget_target_amount=budget_target_amount,
        confidence=0.85,
        reason="Test strategy.",
    )


def _make_day_plan(num_days: int = 1) -> TripDayPlan:
    themes = [DayTheme.ARRIVAL] + [DayTheme.EXPLORATION] * (num_days - 2) + [DayTheme.DEPARTURE]
    intensities = [DayIntensity.LIGHT] + [DayIntensity.MODERATE] * (num_days - 2) + [DayIntensity.LIGHT]
    if num_days == 1:
        themes = [DayTheme.ARRIVAL]
        intensities = [DayIntensity.LIGHT]
    elif num_days == 2:
        themes = [DayTheme.ARRIVAL, DayTheme.DEPARTURE]
        intensities = [DayIntensity.LIGHT, DayIntensity.LIGHT]

    days = [
        _make_day_strategy(
            day_number=i + 1,
            theme=themes[i],
            intensity=intensities[i],
            budget_target_amount=Decimal("500.00"),
        )
        for i in range(num_days)
    ]
    return TripDayPlan(
        trip_id="trip-001",
        destination_city="Goa",
        origin_city="Mumbai",
        num_days=num_days,
        days=tuple(days),
        overall_confidence=0.85,
        metadata={"prompt_name": "day_strategy", "analysis_id": "analysis-001"},
    )


def _valid_llm_response(num_days: int = 1) -> str:
    """Minimal valid ItineraryLLMResponse JSON for a given number of days."""
    days = []
    for i in range(num_days):
        day_num = i + 1
        if day_num == 1:
            activities = [
                {
                    "sequence": 1, "time": "15:00", "activity_type": "transport_arrive",
                    "title": "Fly to Goa", "description": "Arrive at Dabolim airport.",
                },
                {
                    "sequence": 2, "time": "17:30", "activity_type": "hotel_checkin",
                    "title": "Check in to hotel", "description": "Check into the hotel.",
                },
                {
                    "sequence": 3, "time": "20:00", "activity_type": "meal",
                    "title": "Welcome dinner", "description": "Enjoy seafood by the beach.",
                },
            ]
            title = "Arrival in Goa"
        elif day_num == num_days and num_days > 1:
            activities = [
                {
                    "sequence": 1, "time": "10:00", "activity_type": "hotel_checkout",
                    "title": "Check out", "description": "Check out from the hotel.",
                },
                {
                    "sequence": 2, "time": "12:00", "activity_type": "meal",
                    "title": "Farewell lunch", "description": "Quick lunch before departure.",
                },
                {
                    "sequence": 3, "time": "14:00", "activity_type": "transport_depart",
                    "title": "Fly home", "description": "Depart from Dabolim airport.",
                },
            ]
            title = "Departure Day"
        else:
            activities = [
                {
                    "sequence": 1, "time": "09:00", "activity_type": "meal",
                    "title": "Breakfast", "description": "Breakfast at hotel.",
                },
                {
                    "sequence": 2, "time": "10:00", "activity_type": "attraction",
                    "title": "Basilica of Bom Jesus",
                    "description": "Visit the historic UNESCO church.",
                    "catalogue_ref": "basilica_bom_jesus",
                },
                {
                    "sequence": 3, "time": "13:00", "activity_type": "meal",
                    "title": "Lunch at beach shack", "description": "Fresh seafood at Calangute.",
                },
                {
                    "sequence": 4, "time": "15:00", "activity_type": "attraction",
                    "title": "Calangute Beach",
                    "description": "Relax at the famous beach.",
                    "catalogue_ref": "calangute_beach",
                },
            ]
            title = f"Exploration Day {day_num}"

        days.append({
            "day_number": day_num,
            "title": title,
            "activities": activities,
            "hotel_name": "Taj Fort Aguada",
            "hotel_zone": "North Goa",
            "meals_summary": ["Breakfast: hotel buffet", "Dinner: seafood restaurant"],
            "ai_notes": f"Day {day_num} tips.",
        })

    return json.dumps({
        "days": days,
        "overall_confidence": 0.88,
        "planning_notes": "Best visited October to February.",
    })


def _make_service(
    mock: MockLLMProvider | None = None,
    max_retries: int = 2,
) -> ItineraryGenerationService:
    return ItineraryGenerationService(
        provider=mock or MockLLMProvider(),
        renderer=PromptRenderer(),
        registry=create_default_registry(),
        max_retries=max_retries,
    )


def _make_fake_budget_allocation(
    hotel: Decimal = Decimal("3000.00"),
    food: Decimal = Decimal("1500.00"),
    transport: Decimal = Decimal("2000.00"),
    misc: Decimal = Decimal("500.00"),
):
    """Minimal fake BudgetAllocation with controllable amounts."""
    from services.budget.domain import BudgetCategory

    class _FakeAllocation:
        def amount(self, category: BudgetCategory) -> Decimal:
            mapping = {
                BudgetCategory.ACCOMMODATION: hotel,
                BudgetCategory.FOOD: food,
                BudgetCategory.TRANSPORT: transport,
                BudgetCategory.MISC: misc,
            }
            return mapping[category]

    return _FakeAllocation()


# ===========================================================================
# build_itinerary_context()
# ===========================================================================

class TestBuildItineraryContext:
    def test_returns_dict(self):
        svc = _make_service()
        ctx = _make_context()
        analysis = _make_analysis()
        day_plan = _make_day_plan(num_days=1)
        result = svc.build_itinerary_context(analysis, day_plan, ctx)
        assert isinstance(result, dict)

    def test_includes_required_trip_identity_keys(self):
        svc = _make_service()
        result = svc.build_itinerary_context(_make_analysis(), _make_day_plan(), _make_context())
        for key in ("destination_city", "origin_city", "num_days", "departure_date", "num_travelers"):
            assert key in result, f"Missing key: {key!r}"

    def test_includes_analysis_strategy_fields(self):
        svc = _make_service()
        result = svc.build_itinerary_context(_make_analysis(), _make_day_plan(), _make_context())
        for key in ("trip_style", "pacing", "priority_categories",
                    "hotel_zone_strategy", "transport_strategy", "food_strategy"):
            assert key in result, f"Missing strategy key: {key!r}"

    def test_strategy_values_correct(self):
        svc = _make_service()
        result = svc.build_itinerary_context(_make_analysis(), _make_day_plan(), _make_context())
        assert result["trip_style"] == "leisure"
        assert result["pacing"] == "balanced"

    def test_includes_day_plans_key(self):
        svc = _make_service()
        result = svc.build_itinerary_context(_make_analysis(), _make_day_plan(3), _make_context(3))
        assert "day_plans" in result
        assert len(result["day_plans"]) == 3

    def test_day_plan_has_no_cost_amounts(self):
        """Per-day context must not expose budget amounts — only qualitative labels."""
        svc = _make_service()
        result = svc.build_itinerary_context(_make_analysis(), _make_day_plan(3), _make_context(3))
        for day_ctx in result["day_plans"]:
            assert "budget_target_amount" not in day_ctx
            assert "amount" not in str(day_ctx.get("budget_label", ""))

    def test_day_plan_context_has_budget_label(self):
        svc = _make_service()
        result = svc.build_itinerary_context(_make_analysis(), _make_day_plan(3), _make_context(3))
        for day_ctx in result["day_plans"]:
            assert "budget_label" in day_ctx
            assert day_ctx["budget_label"] in ("light", "moderate", "full")

    def test_missing_registry_raises_context_error(self):
        empty_registry = PromptRegistry()
        svc = ItineraryGenerationService(
            provider=MockLLMProvider(),
            renderer=PromptRenderer(),
            registry=empty_registry,
        )
        with pytest.raises(ItineraryContextError):
            svc.build_itinerary_context(_make_analysis(), _make_day_plan(), _make_context())


# ===========================================================================
# render_prompt()
# ===========================================================================

class TestRenderPrompt:
    def _ctx(self, num_days: int = 1) -> dict:
        svc = _make_service()
        return svc.build_itinerary_context(
            _make_analysis(), _make_day_plan(num_days), _make_context(num_days)
        )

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
        assert "leisure" in result

    def test_render_has_no_cost_field_in_schema(self):
        """The JSON schema section must not define cost/price fields.
        Note: ₹ may appear in context variables (budget_summary); that is
        expected — the constraint is that the LLM output schema has no cost fields."""
        svc = _make_service()
        result = svc.render_prompt(self._ctx())
        assert '"cost"' not in result
        assert '"price"' not in result

    def test_render_called_once_per_attempt(self):
        """render_prompt is called once in the happy-path flow."""
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(1))
        svc = _make_service(mock)
        asyncio.run(svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1)))
        # One call was made to the LLM
        assert mock.call_count == 1


# ===========================================================================
# generate() — happy path
# ===========================================================================

class TestGenerateHappyPath:
    def _run(self, num_days: int = 1, budget_allocation=None):
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(num_days))
        svc = _make_service(mock)
        ctx = _make_context(num_days=num_days, budget_allocation=budget_allocation)
        return asyncio.run(svc.generate(_make_analysis(), _make_day_plan(num_days), ctx))

    def test_returns_tuple_of_itinerary_and_log(self):
        result = self._run()
        assert isinstance(result, tuple)
        itinerary, log = result
        assert isinstance(itinerary, GeneratedItinerary)
        assert isinstance(log, ItineraryGenerationLog)

    def test_itinerary_has_correct_num_days_one(self):
        itinerary, _ = self._run(num_days=1)
        assert itinerary.num_days == 1
        assert len(itinerary.days) == 1

    def test_itinerary_has_correct_num_days_three(self):
        itinerary, _ = self._run(num_days=3)
        assert itinerary.num_days == 3
        assert len(itinerary.days) == 3

    def test_itinerary_has_correct_num_days_five(self):
        itinerary, _ = self._run(num_days=5)
        assert itinerary.num_days == 5
        assert len(itinerary.days) == 5

    def test_destination_city_set(self):
        itinerary, _ = self._run()
        assert itinerary.destination_city == "Goa"

    def test_origin_city_set(self):
        itinerary, _ = self._run()
        assert itinerary.origin_city == "Mumbai"

    def test_trip_id_set(self):
        itinerary, _ = self._run()
        assert itinerary.trip_id == "trip-001"

    def test_overall_confidence_in_range(self):
        itinerary, _ = self._run()
        assert 0.0 <= itinerary.overall_confidence <= 1.0

    def test_days_sorted_by_day_number(self):
        itinerary, _ = self._run(num_days=3)
        nums = [d.day_number for d in itinerary.days]
        assert nums == sorted(nums)

    def test_activities_sorted_by_sequence_within_day(self):
        itinerary, _ = self._run(num_days=3)
        for day in itinerary.days:
            seqs = [a.sequence for a in day.activities]
            assert seqs == sorted(seqs)

    def test_planning_notes_preserved(self):
        itinerary, _ = self._run()
        assert itinerary.planning_notes == "Best visited October to February."

    def test_planning_notes_none_when_null(self):
        mock = MockLLMProvider()
        response = json.dumps({
            "days": [
                {
                    "day_number": 1, "title": "Arrival",
                    "activities": [
                        {"sequence": 1, "time": "15:00", "activity_type": "transport_arrive",
                         "title": "Arrive", "description": "Land at airport."},
                        {"sequence": 2, "time": "17:00", "activity_type": "hotel_checkin",
                         "title": "Check in", "description": "Check in to hotel."},
                    ],
                    "meals_summary": [],
                }
            ],
            "overall_confidence": 0.8,
            "planning_notes": None,
        })
        mock.add_response(response)
        svc = _make_service(mock)
        itinerary, _ = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1))
        )
        assert itinerary.planning_notes is None

    def test_itinerary_is_frozen(self):
        from pydantic import ValidationError
        itinerary, _ = self._run()
        with pytest.raises((ValidationError, TypeError)):
            itinerary.destination_city = "Delhi"  # type: ignore[misc]

    def test_result_is_complete(self):
        itinerary, _ = self._run(num_days=3)
        assert itinerary.is_complete is True

    def test_metadata_contains_prompt_info(self):
        itinerary, _ = self._run()
        assert itinerary.metadata["prompt_name"] == "itinerary_gen"
        assert itinerary.metadata["prompt_version"] == "1.1.0"

    def test_metadata_contains_analysis_id_and_plan_id(self):
        itinerary, _ = self._run()
        assert "analysis_id" in itinerary.metadata
        assert "plan_id" in itinerary.metadata


# ===========================================================================
# Cost injection
# ===========================================================================

class TestCostInjection:
    def test_activities_cost_from_day_strategy_budget_target(self):
        """daily_cost_activities must equal DayStrategy.budget_target_amount."""
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(1))
        svc = _make_service(mock)

        # Create day_plan with known budget_target_amount
        day = _make_day_strategy(1, budget_target_amount=Decimal("750.00"))
        day_plan = TripDayPlan(
            trip_id="trip-001",
            destination_city="Goa",
            origin_city="Mumbai",
            num_days=1,
            days=(day,),
            overall_confidence=0.85,
            metadata={},
        )
        itinerary, _ = asyncio.run(svc.generate(_make_analysis(), day_plan, _make_context(1)))
        assert itinerary.days[0].daily_cost_activities == Decimal("750.00")

    def test_hotel_cost_per_day_equal_split(self):
        """daily_cost_hotel = budget_allocation.amount(ACCOMMODATION) / num_days."""
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(3))
        svc = _make_service(mock)
        allocation = _make_fake_budget_allocation(hotel=Decimal("3000.00"))
        ctx = _make_context(num_days=3, budget_allocation=allocation)
        itinerary, _ = asyncio.run(svc.generate(_make_analysis(), _make_day_plan(3), ctx))

        expected_per_day = (Decimal("3000.00") / Decimal("3")).quantize(Decimal("0.01"))
        for day in itinerary.days:
            assert day.daily_cost_hotel == expected_per_day

    def test_food_cost_per_day_equal_split(self):
        """daily_cost_food = budget_allocation.amount(FOOD) / num_days."""
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(3))
        svc = _make_service(mock)
        allocation = _make_fake_budget_allocation(food=Decimal("1500.00"))
        ctx = _make_context(num_days=3, budget_allocation=allocation)
        itinerary, _ = asyncio.run(svc.generate(_make_analysis(), _make_day_plan(3), ctx))

        expected_per_day = (Decimal("1500.00") / Decimal("3")).quantize(Decimal("0.01"))
        for day in itinerary.days:
            assert day.daily_cost_food == expected_per_day

    def test_no_allocation_gives_zero_hotel_food_costs(self):
        """When budget_allocation=None, hotel/food costs are all Decimal('0')."""
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(1))
        svc = _make_service(mock)
        itinerary, _ = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1))
        )
        assert itinerary.days[0].daily_cost_hotel == Decimal("0")
        assert itinerary.days[0].daily_cost_food == Decimal("0")

    def test_transport_total_from_allocation(self):
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(1))
        svc = _make_service(mock)
        allocation = _make_fake_budget_allocation(transport=Decimal("2000.00"))
        ctx = _make_context(num_days=1, budget_allocation=allocation)
        itinerary, _ = asyncio.run(svc.generate(_make_analysis(), _make_day_plan(1), ctx))
        assert itinerary.total_cost_transport == Decimal("2000.00")

    def test_misc_total_from_allocation(self):
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(1))
        svc = _make_service(mock)
        allocation = _make_fake_budget_allocation(misc=Decimal("500.00"))
        ctx = _make_context(num_days=1, budget_allocation=allocation)
        itinerary, _ = asyncio.run(svc.generate(_make_analysis(), _make_day_plan(1), ctx))
        assert itinerary.total_cost_misc == Decimal("500.00")

    def test_grand_total_equals_sum_of_five_categories(self):
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(1))
        svc = _make_service(mock)
        allocation = _make_fake_budget_allocation(
            hotel=Decimal("3000.00"), food=Decimal("1500.00"),
            transport=Decimal("2000.00"), misc=Decimal("500.00"),
        )
        ctx = _make_context(num_days=1, budget_allocation=allocation)
        itinerary, _ = asyncio.run(svc.generate(_make_analysis(), _make_day_plan(1), ctx))
        expected = (
            itinerary.total_cost_activities
            + itinerary.total_cost_hotel
            + itinerary.total_cost_food
            + itinerary.total_cost_transport
            + itinerary.total_cost_misc
        )
        assert itinerary.grand_total_cost == expected

    def test_total_cost_activities_is_sum_of_day_activities(self):
        """total_cost_activities must equal Σ daily_cost_activities."""
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(3))
        svc = _make_service(mock)
        itinerary, _ = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(3), _make_context(3))
        )
        expected = sum(d.daily_cost_activities for d in itinerary.days)
        assert itinerary.total_cost_activities == expected

    def test_activity_cost_is_always_zero_on_domain(self):
        """GeneratedActivity.cost must always be Decimal('0') in Phase 6D."""
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(3))
        svc = _make_service(mock)
        itinerary, _ = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(3), _make_context(3))
        )
        for day in itinerary.days:
            for act in day.activities:
                assert act.cost == Decimal("0")

    def test_cost_uses_decimal_not_float(self):
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(1))
        svc = _make_service(mock)
        allocation = _make_fake_budget_allocation(hotel=Decimal("1000.00"))
        ctx = _make_context(num_days=1, budget_allocation=allocation)
        itinerary, _ = asyncio.run(svc.generate(_make_analysis(), _make_day_plan(1), ctx))
        assert isinstance(itinerary.days[0].daily_cost_hotel, Decimal)
        assert isinstance(itinerary.grand_total_cost, Decimal)


# ===========================================================================
# Service-level validation
# ===========================================================================

class TestServiceLevelValidation:
    def test_wrong_day_count_raises_validation_error(self):
        """LLM returns 1 day but num_days=3 → error."""
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(1))   # returns 1 day
        svc = _make_service(mock, max_retries=1)
        with pytest.raises(ItineraryGenerationValidationError):
            asyncio.run(
                svc.generate(_make_analysis(), _make_day_plan(3), _make_context(3))
            )

    def test_wrong_day_count_too_many_raises(self):
        """LLM returns 3 days but num_days=1 → error."""
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(3))   # returns 3 days
        svc = _make_service(mock, max_retries=1)
        with pytest.raises(ItineraryGenerationValidationError):
            asyncio.run(
                svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1))
            )

    def test_validation_error_contains_trip_id(self):
        mock = MockLLMProvider(default_response="{}")
        svc = _make_service(mock, max_retries=1)
        with pytest.raises(ItineraryGenerationValidationError) as exc_info:
            asyncio.run(
                svc.generate(
                    _make_analysis(trip_id="trip-xyz"),
                    _make_day_plan(1),
                    _make_context(1, trip_id="trip-xyz"),
                )
            )
        assert exc_info.value.trip_id == "trip-xyz"


# ===========================================================================
# Retry logic
# ===========================================================================

class TestRetryLogic:
    def test_first_fail_then_succeed(self):
        mock = MockLLMProvider()
        mock.set_next_error(LLMValidationError(
            "bad JSON", provider="mock", raw_content="{bad}", schema_name="ItineraryLLMResponse"
        ))
        mock.add_response(_valid_llm_response(1))
        svc = _make_service(mock, max_retries=2)
        itinerary, log = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1))
        )
        assert log.retry_count == 1
        assert mock.call_count == 2

    def test_all_retries_exhausted_raises(self):
        mock = MockLLMProvider(default_response="{invalid}")
        svc = _make_service(mock, max_retries=2)
        with pytest.raises(ItineraryGenerationValidationError) as exc_info:
            asyncio.run(
                svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1))
            )
        assert "2 attempt" in str(exc_info.value)

    def test_max_retries_one_calls_once_then_fails(self):
        mock = MockLLMProvider(default_response="{invalid}")
        svc = _make_service(mock, max_retries=1)
        with pytest.raises(ItineraryGenerationValidationError):
            asyncio.run(
                svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1))
            )
        assert mock.call_count == 1

    def test_retry_count_zero_on_first_success(self):
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(1))
        svc = _make_service(mock)
        _, log = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1))
        )
        assert log.retry_count == 0

    def test_finish_reason_length_triggers_retry(self):
        """finish_reason='length' means truncated JSON — should trigger retry."""
        from unittest.mock import AsyncMock, MagicMock, patch
        mock_provider = MockLLMProvider()

        # First response: truncated (finish_reason=length)
        truncated_response = MagicMock()
        truncated_response.content = "{truncated"
        truncated_response.finish_reason = "length"
        truncated_response.model = "mock/mock"
        truncated_response.usage = MagicMock(prompt_tokens=100, completion_tokens=50)

        # Second response: valid
        valid_response = MagicMock()
        valid_response.content = _valid_llm_response(1)
        valid_response.finish_reason = "stop"
        valid_response.model = "mock/mock"
        valid_response.usage = MagicMock(prompt_tokens=100, completion_tokens=200)

        call_count = [0]

        async def patched_generate(request):
            call_count[0] += 1
            if call_count[0] == 1:
                return truncated_response
            return valid_response

        svc = _make_service(mock_provider, max_retries=2)
        svc._provider.generate = patched_generate  # type: ignore[method-assign]

        itinerary, log = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1))
        )
        assert log.retry_count == 1
        assert call_count[0] == 2


# ===========================================================================
# Provider error propagation (no retry)
# ===========================================================================

class TestProviderErrorPropagation:
    def test_timeout_error_propagates(self):
        mock = MockLLMProvider()
        mock.set_next_error(LLMTimeoutError("timeout", provider="mock"))
        svc = _make_service(mock)
        with pytest.raises(LLMTimeoutError):
            asyncio.run(svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1)))

    def test_rate_limit_error_propagates(self):
        mock = MockLLMProvider()
        mock.set_next_error(LLMRateLimitError("rate limited", provider="mock"))
        svc = _make_service(mock)
        with pytest.raises(LLMRateLimitError):
            asyncio.run(svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1)))

    def test_timeout_does_not_retry(self):
        mock = MockLLMProvider()
        mock.set_next_error(LLMTimeoutError("timeout", provider="mock"))
        svc = _make_service(mock)
        with pytest.raises(LLMTimeoutError):
            asyncio.run(svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1)))
        assert mock.call_count == 1

    def test_rate_limit_does_not_retry(self):
        mock = MockLLMProvider()
        mock.set_next_error(LLMRateLimitError("rate limited", provider="mock"))
        svc = _make_service(mock)
        with pytest.raises(LLMRateLimitError):
            asyncio.run(svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1)))
        assert mock.call_count == 1


# ===========================================================================
# Structural warnings (does not raise)
# ===========================================================================

class TestStructuralWarnings:
    def test_missing_hotel_checkin_on_day_1_does_not_raise(self):
        """Missing hotel_checkin on day 1 should warn but not raise."""
        response = json.dumps({
            "days": [
                {
                    "day_number": 1, "title": "Arrival",
                    "activities": [
                        {"sequence": 1, "time": "15:00", "activity_type": "transport_arrive",
                         "title": "Arrive", "description": "Land at airport."},
                        # hotel_checkin deliberately missing
                    ],
                    "meals_summary": [],
                }
            ],
            "overall_confidence": 0.75,
            "planning_notes": None,
        })
        mock = MockLLMProvider()
        mock.add_response(response)
        svc = _make_service(mock)
        # Should succeed despite missing hotel_checkin
        itinerary, _ = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1))
        )
        assert itinerary.num_days == 1

    def test_missing_hotel_checkout_on_last_day_does_not_raise(self):
        """Missing hotel_checkout on last day should warn but not raise."""
        response = json.dumps({
            "days": [
                {
                    "day_number": 1, "title": "Day",
                    "activities": [
                        {"sequence": 1, "time": "10:00", "activity_type": "meal",
                         "title": "Breakfast", "description": "Morning breakfast."},
                        # hotel_checkout deliberately missing
                        {"sequence": 2, "time": "14:00", "activity_type": "transport_depart",
                         "title": "Depart", "description": "Head to airport."},
                    ],
                    "meals_summary": [],
                }
            ],
            "overall_confidence": 0.75,
            "planning_notes": None,
        })
        mock = MockLLMProvider()
        mock.add_response(response)
        svc = _make_service(mock)
        itinerary, _ = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1))
        )
        assert itinerary.num_days == 1

    def test_departure_day_late_attraction_does_not_raise(self):
        """An attraction after 14:00 on departure day warns only — no raise."""
        response = json.dumps({
            "days": [
                {
                    "day_number": 1, "title": "Departure",
                    "activities": [
                        {"sequence": 1, "time": "10:00", "activity_type": "hotel_checkout",
                         "title": "Checkout", "description": "Check out."},
                        {"sequence": 2, "time": "15:30", "activity_type": "attraction",
                         "title": "Late Beach Visit",
                         "description": "Visit the beach on the way to airport."},
                        {"sequence": 3, "time": "18:00", "activity_type": "transport_depart",
                         "title": "Depart", "description": "Fly home."},
                    ],
                    "meals_summary": [],
                }
            ],
            "overall_confidence": 0.7,
            "planning_notes": None,
        })
        mock = MockLLMProvider()
        mock.add_response(response)
        svc = _make_service(mock)
        itinerary, _ = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1))
        )
        assert itinerary.num_days == 1


# ===========================================================================
# Audit log
# ===========================================================================

class TestAuditLog:
    def _run_and_get_log(self, num_days: int = 1):
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(num_days))
        svc = _make_service(mock)
        itinerary, log = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(num_days), _make_context(num_days))
        )
        return itinerary, log

    def test_log_itinerary_id_matches(self):
        itinerary, log = self._run_and_get_log()
        assert log.itinerary_id == itinerary.itinerary_id

    def test_log_trip_id_matches(self):
        itinerary, log = self._run_and_get_log()
        assert log.trip_id == itinerary.trip_id

    def test_log_overall_confidence_set(self):
        _, log = self._run_and_get_log()
        assert 0.0 <= log.overall_confidence <= 1.0

    def test_log_llm_model_set(self):
        _, log = self._run_and_get_log()
        assert log.llm_model is not None

    def test_log_latency_ms_set(self):
        _, log = self._run_and_get_log()
        assert log.latency_ms is not None
        assert log.latency_ms >= 0

    def test_log_token_counts_set(self):
        _, log = self._run_and_get_log()
        assert log.prompt_tokens is not None
        assert log.completion_tokens is not None

    def test_log_retry_count_zero_first_success(self):
        _, log = self._run_and_get_log()
        assert log.retry_count == 0

    def test_log_retry_count_one_after_one_retry(self):
        mock = MockLLMProvider()
        mock.set_next_error(LLMValidationError(
            "bad", provider="mock", raw_content="{}", schema_name="ItineraryLLMResponse"
        ))
        mock.add_response(_valid_llm_response(1))
        svc = _make_service(mock, max_retries=2)
        _, log = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(1), _make_context(1))
        )
        assert log.retry_count == 1

    def test_log_prompt_version_set(self):
        _, log = self._run_and_get_log()
        assert log.prompt_version == "itinerary_gen_v1"

    def test_log_is_frozen(self):
        from pydantic import ValidationError
        _, log = self._run_and_get_log()
        with pytest.raises((ValidationError, TypeError)):
            log.retry_count = 99  # type: ignore[misc]

    def test_log_created_at_is_utc(self):
        _, log = self._run_and_get_log()
        assert log.created_at.tzinfo is not None


# ===========================================================================
# Varying trip lengths
# ===========================================================================

class TestVaryingTripLengths:
    @pytest.mark.parametrize("num_days", [1, 3, 5])
    def test_correct_num_days_in_result(self, num_days: int):
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(num_days))
        svc = _make_service(mock)
        itinerary, _ = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(num_days), _make_context(num_days))
        )
        assert itinerary.num_days == num_days
        assert len(itinerary.days) == num_days

    @pytest.mark.parametrize("num_days", [1, 3, 5])
    def test_each_day_has_date_set(self, num_days: int):
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(num_days))
        svc = _make_service(mock)
        itinerary, _ = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(num_days), _make_context(num_days))
        )
        for i, day in enumerate(itinerary.days):
            expected_date = date(2026, 12, 1 + i)
            assert day.date == expected_date

    @pytest.mark.parametrize("num_days", [1, 3, 5])
    def test_all_activities_have_zero_cost(self, num_days: int):
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(num_days))
        svc = _make_service(mock)
        itinerary, _ = asyncio.run(
            svc.generate(_make_analysis(), _make_day_plan(num_days), _make_context(num_days))
        )
        for day in itinerary.days:
            for act in day.activities:
                assert act.cost == Decimal("0")

    @pytest.mark.parametrize("num_days", [1, 3, 5])
    def test_theme_and_intensity_from_day_strategy(self, num_days: int):
        """theme and intensity on GeneratedDay must come from TripDayPlan, not LLM."""
        mock = MockLLMProvider()
        mock.add_response(_valid_llm_response(num_days))
        svc = _make_service(mock)
        day_plan = _make_day_plan(num_days)
        itinerary, _ = asyncio.run(
            svc.generate(_make_analysis(), day_plan, _make_context(num_days))
        )
        for gen_day in itinerary.days:
            strategy = next(d for d in day_plan.days if d.day_number == gen_day.day_number)
            assert gen_day.theme == strategy.theme.value
            assert gen_day.intensity == strategy.intensity.value
