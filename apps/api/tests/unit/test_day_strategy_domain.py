"""
Unit tests for Day Strategy domain models — Phase 6C.

Covers:
  DayTheme, DayIntensity enums
  DayStrategy — creation, validators, frozen, budget_weight/amount, properties
  TripDayPlan — creation, ordering, get_day(), arrival/departure, budget totals
  DayStrategyLogEntry — from_strategy(), numeric budget fields
  DayStrategyLog — from_plan(), get_entry(), properties
"""

from __future__ import annotations

from decimal import Decimal

import pytest
from pydantic import ValidationError

from services.ai.day_strategy.domain import (
    DayIntensity,
    DayStrategy,
    DayStrategyLog,
    DayStrategyLogEntry,
    DayTheme,
    TripDayPlan,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_day(
    day_number: int = 1,
    theme: DayTheme = DayTheme.EXPLORATION,
    intensity: DayIntensity = DayIntensity.MODERATE,
    focus_categories: list[str] | None = None,
    budget_weight: float = 1.0,
    budget_target_amount: Decimal = Decimal("2500.00"),
    confidence: float = 0.85,
    reason: str = "Good mix of heritage and food sites for this day.",
) -> DayStrategy:
    return DayStrategy(
        day_number=day_number,
        theme=theme,
        intensity=intensity,
        focus_categories=focus_categories or ["heritage", "food"],
        budget_weight=budget_weight,
        budget_target_amount=budget_target_amount,
        confidence=confidence,
        reason=reason,
    )


def _make_plan(num_days: int = 3) -> TripDayPlan:
    themes = [DayTheme.ARRIVAL, DayTheme.EXPLORATION, DayTheme.DEPARTURE]
    intensities = [DayIntensity.LIGHT, DayIntensity.MODERATE, DayIntensity.LIGHT]
    weights = [0.4, 1.2, 0.4]
    amounts = [Decimal("1000"), Decimal("3000"), Decimal("1000")]
    days = tuple(
        _make_day(
            day_number=i + 1,
            theme=themes[i % len(themes)],
            intensity=intensities[i % len(intensities)],
            budget_weight=weights[i % len(weights)],
            budget_target_amount=amounts[i % len(amounts)],
        )
        for i in range(num_days)
    )
    return TripDayPlan(
        destination_city="Varanasi",
        trip_id="trip-001",
        num_days=num_days,
        days=days,
        total_activities_budget=Decimal("5000"),
        overall_confidence=0.85,
        planning_notes="Best visited in winter.",
    )


# ---------------------------------------------------------------------------
# DayTheme enum
# ---------------------------------------------------------------------------

class TestDayThemeEnum:
    def test_all_six_values_present(self):
        values = {e.value for e in DayTheme}
        assert values == {"arrival", "exploration", "deep_dive", "relaxation", "departure", "transit"}

    def test_values_are_lowercase_strings(self):
        for e in DayTheme:
            assert e.value == e.value.lower()

    def test_str_subclass(self):
        assert isinstance(DayTheme.ARRIVAL, str)
        assert DayTheme.ARRIVAL == "arrival"

    def test_round_trip_from_string(self):
        assert DayTheme("exploration") == DayTheme.EXPLORATION
        assert DayTheme("deep_dive") == DayTheme.DEEP_DIVE

    def test_invalid_value_raises(self):
        with pytest.raises(ValueError):
            DayTheme("sightseeing")


# ---------------------------------------------------------------------------
# DayIntensity enum
# ---------------------------------------------------------------------------

class TestDayIntensityEnum:
    def test_all_three_values_present(self):
        values = {e.value for e in DayIntensity}
        assert values == {"light", "moderate", "full"}

    def test_str_subclass(self):
        assert isinstance(DayIntensity.FULL, str)

    def test_round_trip(self):
        assert DayIntensity("light") == DayIntensity.LIGHT
        assert DayIntensity("full") == DayIntensity.FULL

    def test_invalid_value_raises(self):
        with pytest.raises(ValueError):
            DayIntensity("extreme")


# ---------------------------------------------------------------------------
# DayStrategy
# ---------------------------------------------------------------------------

class TestDayStrategy:
    def test_creation_happy_path(self):
        d = _make_day(day_number=1, theme=DayTheme.ARRIVAL, intensity=DayIntensity.LIGHT)
        assert d.day_number == 1
        assert d.theme == DayTheme.ARRIVAL
        assert d.intensity == DayIntensity.LIGHT

    def test_day_number_must_be_ge_1(self):
        with pytest.raises(ValidationError):
            _make_day(day_number=0)

    # Budget weight validation
    def test_budget_weight_zero_allowed(self):
        d = _make_day(budget_weight=0.0)
        assert d.budget_weight == 0.0

    def test_budget_weight_two_allowed(self):
        d = _make_day(budget_weight=2.0)
        assert d.budget_weight == 2.0

    def test_budget_weight_above_two_raises(self):
        with pytest.raises(ValidationError):
            _make_day(budget_weight=2.01)

    def test_budget_weight_below_zero_raises(self):
        with pytest.raises(ValidationError):
            _make_day(budget_weight=-0.01)

    # Budget amount validation
    def test_budget_target_amount_stored_as_decimal(self):
        d = _make_day(budget_target_amount=Decimal("1234.56"))
        assert d.budget_target_amount == Decimal("1234.56")
        assert isinstance(d.budget_target_amount, Decimal)

    def test_budget_target_amount_zero_allowed(self):
        d = _make_day(budget_target_amount=Decimal("0"))
        assert d.budget_target_amount == Decimal("0")

    def test_budget_target_amount_negative_raises(self):
        with pytest.raises(ValidationError):
            _make_day(budget_target_amount=Decimal("-1"))

    def test_budget_target_display_contains_rupee(self):
        d = _make_day(budget_target_amount=Decimal("2500"))
        assert "₹" in d.budget_target_display
        assert "2500" in d.budget_target_display

    # Confidence validation
    def test_confidence_zero_allowed(self):
        d = _make_day(confidence=0.0)
        assert d.confidence == 0.0

    def test_confidence_one_allowed(self):
        d = _make_day(confidence=1.0)
        assert d.confidence == 1.0

    def test_confidence_below_zero_raises(self):
        with pytest.raises(ValidationError):
            _make_day(confidence=-0.01)

    def test_confidence_above_one_raises(self):
        with pytest.raises(ValidationError):
            _make_day(confidence=1.01)

    # focus_categories validation
    def test_empty_focus_categories_raises(self):
        with pytest.raises(ValidationError):
            DayStrategy(
                day_number=1, theme=DayTheme.EXPLORATION,
                intensity=DayIntensity.MODERATE,
                focus_categories=[],  # empty — must raise
                budget_weight=1.0,
                budget_target_amount=Decimal("0"),
                confidence=0.85, reason="test",
            )

    def test_empty_focus_categories_raises_via_validator(self):
        """Explicit validator catches empty list even if min_length is not enforced."""
        with pytest.raises((ValidationError, ValueError)):
            DayStrategy(
                day_number=1, theme=DayTheme.EXPLORATION,
                intensity=DayIntensity.MODERATE,
                focus_categories=[],
                budget_weight=1.0,
                budget_target_amount=Decimal("0"),
                confidence=0.85, reason="test",
            )

    def test_blank_only_focus_categories_raises(self):
        with pytest.raises(ValidationError):
            _make_day(focus_categories=["  ", ""])

    def test_focus_categories_stripped(self):
        d = _make_day(focus_categories=["  heritage  ", " food "])
        assert d.focus_categories == ["heritage", "food"]

    def test_blank_reason_raises(self):
        with pytest.raises(ValidationError):
            _make_day(reason="")

    # Properties
    def test_is_light_day_true(self):
        d = _make_day(intensity=DayIntensity.LIGHT)
        assert d.is_light_day is True

    def test_is_light_day_false(self):
        d = _make_day(intensity=DayIntensity.FULL)
        assert d.is_light_day is False

    def test_is_arrival_or_departure_true_arrival(self):
        d = _make_day(theme=DayTheme.ARRIVAL)
        assert d.is_arrival_or_departure is True

    def test_is_arrival_or_departure_true_departure(self):
        d = _make_day(theme=DayTheme.DEPARTURE)
        assert d.is_arrival_or_departure is True

    def test_is_arrival_or_departure_false_exploration(self):
        d = _make_day(theme=DayTheme.EXPLORATION)
        assert d.is_arrival_or_departure is False

    def test_summary_contains_day_number(self):
        d = _make_day(day_number=3)
        assert "Day 3" in d.summary()

    def test_summary_contains_weight(self):
        d = _make_day(budget_weight=1.4)
        assert "1.40" in d.summary()

    def test_summary_contains_budget_amount(self):
        d = _make_day(budget_target_amount=Decimal("3000"))
        assert "3000" in d.summary()

    def test_is_frozen(self):
        d = _make_day()
        with pytest.raises((ValidationError, TypeError)):
            d.theme = DayTheme.TRANSIT  # type: ignore[misc]


# ---------------------------------------------------------------------------
# TripDayPlan
# ---------------------------------------------------------------------------

class TestTripDayPlan:
    def test_creation_happy_path(self):
        plan = _make_plan(num_days=3)
        assert plan.destination_city == "Varanasi"
        assert plan.num_days == 3
        assert plan.trip_id == "trip-001"

    def test_plan_id_auto_generated_unique(self):
        p1 = _make_plan()
        p2 = _make_plan()
        assert p1.plan_id != p2.plan_id

    def test_created_at_set(self):
        plan = _make_plan()
        assert plan.created_at is not None

    def test_total_activities_budget_stored(self):
        plan = _make_plan()
        assert plan.total_activities_budget == Decimal("5000")

    def test_total_allocated_budget_sums_day_amounts(self):
        plan = _make_plan(num_days=3)
        expected = sum(d.budget_target_amount for d in plan.days)
        assert plan.total_allocated_budget == expected

    def test_days_must_be_ordered_ascending(self):
        d1 = _make_day(day_number=1)
        d2 = _make_day(day_number=3)
        d3 = _make_day(day_number=2)
        with pytest.raises(ValidationError):
            TripDayPlan(
                destination_city="Goa",
                num_days=3,
                days=(d1, d2, d3),  # wrong order
                overall_confidence=0.8,
            )

    def test_overall_confidence_above_one_raises(self):
        with pytest.raises(ValidationError):
            TripDayPlan(
                destination_city="Goa",
                num_days=1,
                days=(_make_day(day_number=1),),
                overall_confidence=1.5,
            )

    def test_is_complete_true(self):
        plan = _make_plan(num_days=3)
        assert plan.is_complete is True

    def test_is_complete_false_when_day_count_mismatch(self):
        d1 = _make_day(day_number=1)
        plan = TripDayPlan(
            destination_city="Goa",
            num_days=3,
            days=(d1,),
            overall_confidence=0.7,
        )
        assert plan.is_complete is False

    def test_get_day_returns_correct_day(self):
        plan = _make_plan(num_days=3)
        d = plan.get_day(2)
        assert d is not None
        assert d.day_number == 2

    def test_get_day_returns_none_for_missing(self):
        plan = _make_plan(num_days=3)
        assert plan.get_day(99) is None

    def test_arrival_day_is_day_1(self):
        plan = _make_plan(num_days=3)
        assert plan.arrival_day is not None
        assert plan.arrival_day.day_number == 1

    def test_departure_day_is_last_day(self):
        plan = _make_plan(num_days=3)
        assert plan.departure_day is not None
        assert plan.departure_day.day_number == 3

    def test_average_confidence_computed(self):
        plan = _make_plan(num_days=3)
        avg = plan.average_confidence
        assert 0.0 <= avg <= 1.0

    def test_average_confidence_empty_days_is_zero(self):
        plan = TripDayPlan(
            destination_city="Goa",
            num_days=0,
            days=(),
            overall_confidence=0.5,
        )
        assert plan.average_confidence == 0.0

    def test_summary_contains_destination(self):
        plan = _make_plan()
        assert "Varanasi" in plan.summary()

    def test_summary_contains_confidence(self):
        plan = _make_plan()
        assert "85%" in plan.summary()

    def test_summary_contains_budget(self):
        plan = _make_plan()
        assert "5000" in plan.summary()

    def test_planning_notes_optional(self):
        plan = TripDayPlan(
            destination_city="Goa",
            num_days=1,
            days=(_make_day(day_number=1),),
            overall_confidence=0.8,
        )
        assert plan.planning_notes is None

    def test_metadata_stored(self):
        plan = TripDayPlan(
            destination_city="Goa",
            num_days=1,
            days=(_make_day(day_number=1),),
            overall_confidence=0.8,
            metadata={"prompt_version": "v1"},
        )
        assert plan.metadata["prompt_version"] == "v1"

    def test_is_frozen(self):
        plan = _make_plan()
        with pytest.raises((ValidationError, TypeError)):
            plan.overall_confidence = 0.99  # type: ignore[misc]

    def test_single_day_plan_arrival_equals_departure(self):
        d = _make_day(day_number=1, theme=DayTheme.ARRIVAL)
        plan = TripDayPlan(
            destination_city="Agra",
            num_days=1,
            days=(d,),
            overall_confidence=0.9,
        )
        assert plan.is_complete is True
        assert plan.arrival_day == plan.departure_day


# ---------------------------------------------------------------------------
# DayStrategyLogEntry
# ---------------------------------------------------------------------------

class TestDayStrategyLogEntry:
    def test_creation_direct(self):
        e = DayStrategyLogEntry(
            day_number=1,
            theme="arrival",
            intensity="light",
            budget_weight=0.4,
            budget_target_amount=Decimal("1000"),
            confidence=0.85,
            reason="Check-in day.",
        )
        assert e.day_number == 1
        assert e.budget_weight == 0.4
        assert e.budget_target_amount == Decimal("1000")

    def test_from_strategy_copies_budget_fields(self):
        d = _make_day(
            day_number=2,
            theme=DayTheme.EXPLORATION,
            intensity=DayIntensity.FULL,
            budget_weight=1.5,
            budget_target_amount=Decimal("3750"),
        )
        e = DayStrategyLogEntry.from_strategy(d)
        assert e.day_number == 2
        assert e.theme == "exploration"
        assert e.intensity == "full"
        assert e.budget_weight == 1.5
        assert e.budget_target_amount == Decimal("3750")
        assert e.confidence == d.confidence
        assert e.reason == d.reason

    def test_budget_weight_out_of_range_raises(self):
        with pytest.raises(ValidationError):
            DayStrategyLogEntry(
                day_number=1, theme="arrival", intensity="light",
                budget_weight=3.0, budget_target_amount=Decimal("0"),
                confidence=0.8, reason="r",
            )

    def test_confidence_out_of_range_raises(self):
        with pytest.raises(ValidationError):
            DayStrategyLogEntry(
                day_number=1, theme="arrival", intensity="light",
                budget_weight=1.0, budget_target_amount=Decimal("0"),
                confidence=1.5, reason="r",
            )

    def test_is_frozen(self):
        e = DayStrategyLogEntry(
            day_number=1, theme="arrival", intensity="light",
            budget_weight=0.4, budget_target_amount=Decimal("0"),
            confidence=0.8, reason="r",
        )
        with pytest.raises((ValidationError, TypeError)):
            e.theme = "departure"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# DayStrategyLog
# ---------------------------------------------------------------------------

class TestDayStrategyLog:
    def test_from_plan_creates_correct_entry_count(self):
        plan = _make_plan(num_days=3)
        log = DayStrategyLog.from_plan(plan)
        assert log.entry_count == 3

    def test_from_plan_plan_id_copied(self):
        plan = _make_plan()
        log = DayStrategyLog.from_plan(plan)
        assert log.plan_id == plan.plan_id

    def test_from_plan_trip_id_copied(self):
        plan = _make_plan()
        log = DayStrategyLog.from_plan(plan)
        assert log.trip_id == "trip-001"

    def test_from_plan_overall_confidence_copied(self):
        plan = _make_plan()
        log = DayStrategyLog.from_plan(plan)
        assert log.overall_confidence == plan.overall_confidence

    def test_from_plan_entries_have_budget_amounts(self):
        plan = _make_plan(num_days=3)
        log = DayStrategyLog.from_plan(plan)
        for entry in log.entries:
            assert entry.budget_target_amount >= Decimal("0")
            assert 0.0 <= entry.budget_weight <= 2.0

    def test_from_plan_retry_count_default_zero(self):
        plan = _make_plan()
        log = DayStrategyLog.from_plan(plan)
        assert log.retry_count == 0

    def test_from_plan_retry_count_set(self):
        plan = _make_plan()
        log = DayStrategyLog.from_plan(plan, retry_count=1)
        assert log.retry_count == 1

    def test_from_plan_llm_metadata(self):
        plan = _make_plan()
        log = DayStrategyLog.from_plan(
            plan,
            llm_model="claude-sonnet",
            latency_ms=450.0,
            prompt_tokens=600,
            completion_tokens=300,
        )
        assert log.llm_model == "claude-sonnet"
        assert log.latency_ms == 450.0
        assert log.prompt_tokens == 600
        assert log.completion_tokens == 300

    def test_get_entry_existing_day(self):
        plan = _make_plan(num_days=3)
        log = DayStrategyLog.from_plan(plan)
        entry = log.get_entry(2)
        assert entry is not None
        assert entry.day_number == 2

    def test_get_entry_missing_day_returns_none(self):
        plan = _make_plan(num_days=3)
        log = DayStrategyLog.from_plan(plan)
        assert log.get_entry(99) is None

    def test_average_confidence_computed(self):
        plan = _make_plan(num_days=3)
        log = DayStrategyLog.from_plan(plan)
        avg = log.average_confidence
        assert 0.0 <= avg <= 1.0

    def test_average_confidence_empty_is_zero(self):
        plan = _make_plan()
        log = DayStrategyLog(
            plan_id=plan.plan_id,
            overall_confidence=0.8,
            entries=(),
        )
        assert log.average_confidence == 0.0

    def test_log_id_auto_generated_unique(self):
        plan = _make_plan()
        l1 = DayStrategyLog.from_plan(plan)
        l2 = DayStrategyLog.from_plan(plan)
        assert l1.log_id != l2.log_id

    def test_prompt_version_default(self):
        plan = _make_plan()
        log = DayStrategyLog.from_plan(plan)
        assert log.prompt_version == "day_strategy_v1"

    def test_is_frozen(self):
        plan = _make_plan()
        log = DayStrategyLog.from_plan(plan)
        with pytest.raises((ValidationError, TypeError)):
            log.retry_count = 99  # type: ignore[misc]
