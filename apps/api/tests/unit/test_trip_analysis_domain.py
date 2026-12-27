"""
Unit tests for Trip Analysis domain models — Phase 6B.

Covers:
  TripStyle, ActivityDensity, PacingStyle enums
  PlanningDecision — creation, validation, immutability
  TripStrategy — all 7 fields, average_confidence, decisions()
  TripAnalysis — creation, properties, summary()
  DecisionLogEntry — from_decision()
  PlanningDecisionLog — from_analysis(), get_entry(), properties
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from services.ai.analysis.domain import (
    ActivityDensity,
    DecisionLogEntry,
    PacingStyle,
    PlanningDecision,
    PlanningDecisionLog,
    TripAnalysis,
    TripStrategy,
    TripStyle,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_decision(
    value: str = "cultural",
    confidence: float = 0.85,
    reason: str = "Many heritage sites in this destination.",
) -> PlanningDecision:
    return PlanningDecision(value=value, confidence=confidence, reason=reason)


def _make_strategy(
    trip_style: str = "cultural",
    activity_density: str = "moderate",
    pacing: str = "balanced",
) -> TripStrategy:
    return TripStrategy(
        trip_style=_make_decision(value=trip_style),
        activity_density=_make_decision(value=activity_density, confidence=0.80),
        pacing=_make_decision(value=pacing, confidence=0.75),
        hotel_zone_strategy=_make_decision(value="Old City heritage quarter", confidence=0.90),
        transport_strategy=_make_decision(value="auto-rickshaw + walking", confidence=0.85),
        food_strategy=_make_decision(value="vegetarian thali circuit", confidence=0.88),
        priority_categories=_make_decision(value="heritage, food, market", confidence=0.82),
    )


def _make_analysis(strategy: TripStrategy | None = None) -> TripAnalysis:
    if strategy is None:
        strategy = _make_strategy()
    return TripAnalysis(
        trip_id="trip-001",
        destination_city="Varanasi",
        origin_city="Delhi",
        strategy=strategy,
        overall_confidence=0.85,
        planning_notes="Best visited in winter (Oct–Feb) to avoid extreme heat.",
    )


# ---------------------------------------------------------------------------
# TripStyle enum
# ---------------------------------------------------------------------------

class TestTripStyleEnum:
    def test_all_values_present(self):
        values = {e.value for e in TripStyle}
        assert values == {"adventure", "cultural", "relaxed", "mixed", "business"}

    def test_values_are_lowercase_strings(self):
        for e in TripStyle:
            assert e.value == e.value.lower()

    def test_str_subclass(self):
        assert isinstance(TripStyle.CULTURAL, str)
        assert TripStyle.CULTURAL == "cultural"

    def test_round_trip_from_string(self):
        assert TripStyle("adventure") == TripStyle.ADVENTURE
        assert TripStyle("mixed") == TripStyle.MIXED

    def test_invalid_value_raises(self):
        with pytest.raises(ValueError):
            TripStyle("unknown_style")


# ---------------------------------------------------------------------------
# ActivityDensity enum
# ---------------------------------------------------------------------------

class TestActivityDensityEnum:
    def test_all_values_present(self):
        values = {e.value for e in ActivityDensity}
        assert values == {"sparse", "moderate", "dense"}

    def test_str_subclass(self):
        assert isinstance(ActivityDensity.DENSE, str)

    def test_round_trip(self):
        assert ActivityDensity("sparse") == ActivityDensity.SPARSE


# ---------------------------------------------------------------------------
# PacingStyle enum
# ---------------------------------------------------------------------------

class TestPacingStyleEnum:
    def test_all_values_present(self):
        values = {e.value for e in PacingStyle}
        assert values == {"leisurely", "balanced", "intensive"}

    def test_str_subclass(self):
        assert isinstance(PacingStyle.LEISURELY, str)


# ---------------------------------------------------------------------------
# PlanningDecision
# ---------------------------------------------------------------------------

class TestPlanningDecision:
    def test_creation_happy_path(self):
        d = PlanningDecision(value="cultural", confidence=0.9, reason="Many temples.")
        assert d.value == "cultural"
        assert d.confidence == 0.9
        assert d.reason == "Many temples."

    def test_confidence_zero_allowed(self):
        d = PlanningDecision(value="x", confidence=0.0, reason="y")
        assert d.confidence == 0.0

    def test_confidence_one_allowed(self):
        d = PlanningDecision(value="x", confidence=1.0, reason="y")
        assert d.confidence == 1.0

    def test_confidence_below_zero_raises(self):
        with pytest.raises(ValidationError):
            PlanningDecision(value="x", confidence=-0.01, reason="y")

    def test_confidence_above_one_raises(self):
        with pytest.raises(ValidationError):
            PlanningDecision(value="x", confidence=1.01, reason="y")

    def test_empty_value_raises(self):
        with pytest.raises(ValidationError):
            PlanningDecision(value="", confidence=0.5, reason="y")

    def test_empty_reason_raises(self):
        with pytest.raises(ValidationError):
            PlanningDecision(value="x", confidence=0.5, reason="")

    def test_is_frozen(self):
        d = PlanningDecision(value="x", confidence=0.5, reason="y")
        with pytest.raises(ValidationError):
            d.value = "z"  # type: ignore[misc]

    def test_str_representation(self):
        d = PlanningDecision(value="cultural", confidence=0.85, reason="y")
        result = str(d)
        assert "cultural" in result
        assert "0.85" in result


# ---------------------------------------------------------------------------
# TripStrategy
# ---------------------------------------------------------------------------

class TestTripStrategy:
    def test_creation_requires_all_seven_fields(self):
        s = _make_strategy()
        assert s.trip_style is not None
        assert s.activity_density is not None
        assert s.pacing is not None
        assert s.hotel_zone_strategy is not None
        assert s.transport_strategy is not None
        assert s.food_strategy is not None
        assert s.priority_categories is not None

    def test_missing_field_raises(self):
        with pytest.raises((ValidationError, TypeError)):
            TripStrategy(
                trip_style=_make_decision(),
                # missing all other required fields
            )

    def test_average_confidence_computed(self):
        s = _make_strategy()
        avg = s.average_confidence
        assert 0.0 <= avg <= 1.0

    def test_average_confidence_all_same(self):
        d = _make_decision(confidence=0.8)
        s = TripStrategy(
            trip_style=d,
            activity_density=d,
            pacing=d,
            hotel_zone_strategy=d,
            transport_strategy=d,
            food_strategy=d,
            priority_categories=d,
        )
        assert abs(s.average_confidence - 0.8) < 1e-9

    def test_decisions_returns_all_seven(self):
        s = _make_strategy()
        pairs = s.decisions()
        assert len(pairs) == 7
        names = [name for name, _ in pairs]
        assert "trip_style" in names
        assert "activity_density" in names
        assert "pacing" in names
        assert "hotel_zone_strategy" in names
        assert "transport_strategy" in names
        assert "food_strategy" in names
        assert "priority_categories" in names

    def test_decisions_are_planning_decisions(self):
        s = _make_strategy()
        for _, decision in s.decisions():
            assert isinstance(decision, PlanningDecision)

    def test_is_frozen(self):
        s = _make_strategy()
        with pytest.raises((ValidationError, TypeError)):
            s.pacing = _make_decision()  # type: ignore[misc]


# ---------------------------------------------------------------------------
# TripAnalysis
# ---------------------------------------------------------------------------

class TestTripAnalysis:
    def test_creation_happy_path(self):
        a = _make_analysis()
        assert a.destination_city == "Varanasi"
        assert a.origin_city == "Delhi"
        assert a.overall_confidence == 0.85
        assert a.trip_id == "trip-001"

    def test_analysis_id_auto_generated(self):
        a1 = _make_analysis()
        a2 = _make_analysis()
        assert a1.analysis_id != a2.analysis_id

    def test_created_at_is_set(self):
        a = _make_analysis()
        assert a.created_at is not None

    def test_context_version_default(self):
        a = _make_analysis()
        assert a.context_version == "1.0"

    def test_planning_notes_optional(self):
        a = TripAnalysis(
            destination_city="Goa",
            origin_city="Mumbai",
            strategy=_make_strategy(),
            overall_confidence=0.80,
        )
        assert a.planning_notes is None

    def test_is_high_confidence_true(self):
        a = _make_analysis()  # overall_confidence=0.85
        assert a.is_high_confidence is True

    def test_is_high_confidence_false_below_threshold(self):
        a = TripAnalysis(
            destination_city="Goa",
            origin_city="Mumbai",
            strategy=_make_strategy(),
            overall_confidence=0.70,
        )
        assert a.is_high_confidence is False

    def test_is_low_confidence_true(self):
        a = TripAnalysis(
            destination_city="Goa",
            origin_city="Mumbai",
            strategy=_make_strategy(),
            overall_confidence=0.45,
        )
        assert a.is_low_confidence is True

    def test_is_low_confidence_false(self):
        a = _make_analysis()  # overall_confidence=0.85
        assert a.is_low_confidence is False

    def test_summary_contains_cities(self):
        a = _make_analysis()
        s = a.summary()
        assert "Varanasi" in s
        assert "Delhi" in s

    def test_summary_contains_trip_style(self):
        a = _make_analysis()
        s = a.summary()
        assert "cultural" in s

    def test_summary_contains_confidence(self):
        a = _make_analysis()
        s = a.summary()
        assert "85%" in s

    def test_overall_confidence_out_of_range_raises(self):
        with pytest.raises(ValidationError):
            TripAnalysis(
                destination_city="Goa",
                origin_city="Mumbai",
                strategy=_make_strategy(),
                overall_confidence=1.5,
            )

    def test_is_frozen(self):
        a = _make_analysis()
        with pytest.raises((ValidationError, TypeError)):
            a.overall_confidence = 0.99  # type: ignore[misc]

    def test_metadata_stored(self):
        a = TripAnalysis(
            destination_city="Goa",
            origin_city="Mumbai",
            strategy=_make_strategy(),
            overall_confidence=0.8,
            metadata={"prompt_version": "v1"},
        )
        assert a.metadata["prompt_version"] == "v1"


# ---------------------------------------------------------------------------
# DecisionLogEntry
# ---------------------------------------------------------------------------

class TestDecisionLogEntry:
    def test_creation_direct(self):
        e = DecisionLogEntry(
            field_name="trip_style",
            value="cultural",
            confidence=0.85,
            reason="Many heritage sites.",
        )
        assert e.field_name == "trip_style"
        assert e.value == "cultural"

    def test_from_decision(self):
        d = _make_decision(value="mixed", confidence=0.70, reason="Balanced interests.")
        e = DecisionLogEntry.from_decision("trip_style", d)
        assert e.field_name == "trip_style"
        assert e.value == "mixed"
        assert e.confidence == 0.70
        assert e.reason == "Balanced interests."

    def test_confidence_out_of_range_raises(self):
        with pytest.raises(ValidationError):
            DecisionLogEntry(
                field_name="f",
                value="v",
                confidence=2.0,
                reason="r",
            )

    def test_is_frozen(self):
        e = DecisionLogEntry(field_name="f", value="v", confidence=0.5, reason="r")
        with pytest.raises((ValidationError, TypeError)):
            e.value = "changed"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# PlanningDecisionLog
# ---------------------------------------------------------------------------

class TestPlanningDecisionLog:
    def test_from_analysis_creates_seven_entries(self):
        a = _make_analysis()
        log = PlanningDecisionLog.from_analysis(a)
        assert log.entry_count == 7

    def test_from_analysis_entries_match_strategy(self):
        a = _make_analysis()
        log = PlanningDecisionLog.from_analysis(a)
        entry = log.get_entry("trip_style")
        assert entry is not None
        assert entry.value == "cultural"

    def test_from_analysis_analysis_id_copied(self):
        a = _make_analysis()
        log = PlanningDecisionLog.from_analysis(a)
        assert log.analysis_id == a.analysis_id

    def test_from_analysis_trip_id_copied(self):
        a = _make_analysis()
        log = PlanningDecisionLog.from_analysis(a)
        assert log.trip_id == "trip-001"

    def test_from_analysis_overall_confidence_copied(self):
        a = _make_analysis()
        log = PlanningDecisionLog.from_analysis(a)
        assert log.overall_confidence == a.overall_confidence

    def test_from_analysis_retry_count_default_zero(self):
        a = _make_analysis()
        log = PlanningDecisionLog.from_analysis(a)
        assert log.retry_count == 0

    def test_from_analysis_retry_count_set(self):
        a = _make_analysis()
        log = PlanningDecisionLog.from_analysis(a, retry_count=1)
        assert log.retry_count == 1

    def test_from_analysis_llm_metadata(self):
        a = _make_analysis()
        log = PlanningDecisionLog.from_analysis(
            a,
            llm_model="gpt-4o-mini",
            latency_ms=250.0,
            prompt_tokens=300,
            completion_tokens=150,
        )
        assert log.llm_model == "gpt-4o-mini"
        assert log.latency_ms == 250.0
        assert log.prompt_tokens == 300
        assert log.completion_tokens == 150

    def test_average_confidence_computed(self):
        a = _make_analysis()
        log = PlanningDecisionLog.from_analysis(a)
        avg = log.average_confidence
        assert 0.0 <= avg <= 1.0

    def test_average_confidence_empty_entries(self):
        a = _make_analysis()
        log = PlanningDecisionLog(
            analysis_id=a.analysis_id,
            overall_confidence=0.8,
            entries=(),
        )
        assert log.average_confidence == 0.0

    def test_get_entry_existing_field(self):
        a = _make_analysis()
        log = PlanningDecisionLog.from_analysis(a)
        entry = log.get_entry("hotel_zone_strategy")
        assert entry is not None
        assert entry.field_name == "hotel_zone_strategy"

    def test_get_entry_missing_field_returns_none(self):
        a = _make_analysis()
        log = PlanningDecisionLog.from_analysis(a)
        entry = log.get_entry("nonexistent_field")
        assert entry is None

    def test_log_id_auto_generated(self):
        a = _make_analysis()
        log1 = PlanningDecisionLog.from_analysis(a)
        log2 = PlanningDecisionLog.from_analysis(a)
        assert log1.log_id != log2.log_id

    def test_prompt_version_default(self):
        a = _make_analysis()
        log = PlanningDecisionLog.from_analysis(a)
        assert log.prompt_version == "trip_analysis_v1"

    def test_is_frozen(self):
        a = _make_analysis()
        log = PlanningDecisionLog.from_analysis(a)
        with pytest.raises((ValidationError, TypeError)):
            log.retry_count = 99  # type: ignore[misc]
