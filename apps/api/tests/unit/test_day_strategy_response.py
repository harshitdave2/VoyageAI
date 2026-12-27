"""
Unit tests for DayStrategyResponse schema — Phase 6C.

Covers:
  DayStrategyPayload:
    - Valid construction
    - theme enum validation (all valid values, invalid value)
    - intensity enum validation (all valid values, invalid value)
    - focus_categories validation (empty, blank-only, stripped)
    - budget_weight validation [0.0, 2.0] — numeric only, no string amounts
    - confidence range [0, 1]
    - missing required fields
    - validators normalise theme/intensity to lowercase

  DayStrategyResponse:
    - Valid multi-day response
    - Single-day edge case
    - days ordering validation
    - overall_confidence range
    - planning_notes optional/null
    - Missing required fields
    - JSON round-trip
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from schemas.day_strategy import DayStrategyPayload, DayStrategyResponse
from services.ai.day_strategy.domain import DayIntensity, DayTheme


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_payload(
    day_number: int = 1,
    theme: str = "arrival",
    intensity: str = "light",
    focus_categories: list[str] | None = None,
    budget_weight: float = 0.4,
    confidence: float = 0.85,
    reason: str = "Arrival day — settle in and orientate.",
) -> DayStrategyPayload:
    return DayStrategyPayload(
        day_number=day_number,
        theme=theme,
        intensity=intensity,
        focus_categories=focus_categories or ["orientation", "food"],
        budget_weight=budget_weight,
        confidence=confidence,
        reason=reason,
    )


def _make_response(num_days: int = 3) -> DayStrategyResponse:
    theme_cycle = ["arrival", "exploration", "departure"]
    intensity_cycle = ["light", "moderate", "light"]
    weight_cycle = [0.4, 1.2, 0.4]
    payloads = [
        _make_payload(
            day_number=i + 1,
            theme=theme_cycle[i % len(theme_cycle)],
            intensity=intensity_cycle[i % len(intensity_cycle)],
            budget_weight=weight_cycle[i % len(weight_cycle)],
        )
        for i in range(num_days)
    ]
    return DayStrategyResponse(
        days=payloads,
        overall_confidence=0.82,
        planning_notes="Best visited in winter.",
    )


# ---------------------------------------------------------------------------
# DayStrategyPayload — budget_weight
# ---------------------------------------------------------------------------

class TestDayStrategyPayloadBudgetWeight:
    def test_budget_weight_stored_as_float(self):
        p = _make_payload(budget_weight=1.2)
        assert p.budget_weight == pytest.approx(1.2)

    def test_budget_weight_zero_allowed(self):
        p = _make_payload(budget_weight=0.0)
        assert p.budget_weight == 0.0

    def test_budget_weight_two_allowed(self):
        p = _make_payload(budget_weight=2.0)
        assert p.budget_weight == 2.0

    def test_budget_weight_above_two_raises(self):
        with pytest.raises(ValidationError):
            _make_payload(budget_weight=2.01)

    def test_budget_weight_below_zero_raises(self):
        with pytest.raises(ValidationError):
            _make_payload(budget_weight=-0.01)

    def test_budget_weight_arrival_day_typically_light(self):
        """Arrival days should have low budget_weight (< 1.0)."""
        p = _make_payload(theme="arrival", budget_weight=0.4)
        assert p.budget_weight < 1.0

    def test_budget_weight_full_day_heavier(self):
        """Full exploration days can have weight > 1.0."""
        p = _make_payload(theme="exploration", intensity="full", budget_weight=1.5)
        assert p.budget_weight > 1.0

    def test_no_budget_target_string_field(self):
        """DayStrategyPayload must NOT have a budget_target or budget_amount string field."""
        p = _make_payload()
        assert not hasattr(p, "budget_target")
        assert not hasattr(p, "budget_target_amount")
        assert not hasattr(p, "budget_amount")


# ---------------------------------------------------------------------------
# DayStrategyPayload — theme and intensity
# ---------------------------------------------------------------------------

class TestDayStrategyPayloadThemeIntensity:
    def test_valid_payload(self):
        p = _make_payload()
        assert p.day_number == 1
        assert p.theme == "arrival"
        assert p.intensity == "light"
        assert p.focus_categories == ["orientation", "food"]
        assert p.confidence == pytest.approx(0.85)

    def test_day_number_must_be_ge_1(self):
        with pytest.raises(ValidationError):
            _make_payload(day_number=0)

    @pytest.mark.parametrize("theme", [e.value for e in DayTheme])
    def test_all_valid_themes(self, theme: str):
        p = _make_payload(theme=theme)
        assert p.theme == theme

    def test_invalid_theme_raises(self):
        with pytest.raises(ValidationError):
            _make_payload(theme="sightseeing")

    def test_theme_normalised_to_lowercase(self):
        p = _make_payload(theme="Arrival")
        assert p.theme == "arrival"

    @pytest.mark.parametrize("intensity", [e.value for e in DayIntensity])
    def test_all_valid_intensities(self, intensity: str):
        p = _make_payload(intensity=intensity)
        assert p.intensity == intensity

    def test_invalid_intensity_raises(self):
        with pytest.raises(ValidationError):
            _make_payload(intensity="extreme")

    def test_intensity_normalised_to_lowercase(self):
        p = _make_payload(intensity="Moderate")
        assert p.intensity == "moderate"


# ---------------------------------------------------------------------------
# DayStrategyPayload — focus_categories and confidence
# ---------------------------------------------------------------------------

class TestDayStrategyPayloadOtherFields:
    def test_empty_focus_categories_raises(self):
        with pytest.raises((ValidationError, ValueError)):
            # Call directly — _make_payload helper substitutes [] with default
            DayStrategyPayload(
                day_number=1, theme="arrival", intensity="light",
                focus_categories=[],  # empty — must raise
                budget_weight=0.4, confidence=0.85, reason="r",
            )

    def test_blank_only_focus_categories_raises(self):
        with pytest.raises(ValidationError):
            _make_payload(focus_categories=["  ", ""])

    def test_focus_categories_stripped(self):
        p = _make_payload(focus_categories=["  heritage  ", " food "])
        assert p.focus_categories == ["heritage", "food"]

    def test_single_focus_category_allowed(self):
        p = _make_payload(focus_categories=["heritage"])
        assert len(p.focus_categories) == 1

    def test_confidence_zero_allowed(self):
        p = _make_payload(confidence=0.0)
        assert p.confidence == 0.0

    def test_confidence_one_allowed(self):
        p = _make_payload(confidence=1.0)
        assert p.confidence == 1.0

    def test_confidence_below_zero_raises(self):
        with pytest.raises(ValidationError):
            _make_payload(confidence=-0.01)

    def test_confidence_above_one_raises(self):
        with pytest.raises(ValidationError):
            _make_payload(confidence=1.01)

    @pytest.mark.parametrize("field_name", [
        "day_number", "theme", "intensity", "focus_categories",
        "budget_weight", "confidence", "reason",
    ])
    def test_missing_required_field_raises(self, field_name: str):
        data = {
            "day_number": 1,
            "theme": "arrival",
            "intensity": "light",
            "focus_categories": ["food"],
            "budget_weight": 0.4,
            "confidence": 0.85,
            "reason": "Arrival day.",
        }
        del data[field_name]
        with pytest.raises(ValidationError):
            DayStrategyPayload(**data)


# ---------------------------------------------------------------------------
# DayStrategyResponse
# ---------------------------------------------------------------------------

class TestDayStrategyResponse:
    def test_valid_three_day_response(self):
        r = _make_response(num_days=3)
        assert len(r.days) == 3
        assert r.overall_confidence == pytest.approx(0.82)

    def test_single_day_response(self):
        r = _make_response(num_days=1)
        assert len(r.days) == 1

    def test_planning_notes_optional(self):
        r = DayStrategyResponse(
            days=[_make_payload(day_number=1)],
            overall_confidence=0.8,
        )
        assert r.planning_notes is None

    def test_planning_notes_set(self):
        r = _make_response()
        assert r.planning_notes == "Best visited in winter."

    def test_days_must_be_ascending_order(self):
        p1 = _make_payload(day_number=1)
        p2 = _make_payload(day_number=3)
        p3 = _make_payload(day_number=2)
        with pytest.raises(ValidationError):
            DayStrategyResponse(days=[p1, p2, p3], overall_confidence=0.8)

    def test_overall_confidence_below_zero_raises(self):
        with pytest.raises(ValidationError):
            DayStrategyResponse(
                days=[_make_payload(day_number=1)],
                overall_confidence=-0.1,
            )

    def test_overall_confidence_above_one_raises(self):
        with pytest.raises(ValidationError):
            DayStrategyResponse(
                days=[_make_payload(day_number=1)],
                overall_confidence=1.1,
            )

    def test_overall_confidence_zero_allowed(self):
        r = DayStrategyResponse(
            days=[_make_payload(day_number=1)],
            overall_confidence=0.0,
        )
        assert r.overall_confidence == 0.0

    def test_overall_confidence_one_allowed(self):
        r = DayStrategyResponse(
            days=[_make_payload(day_number=1)],
            overall_confidence=1.0,
        )
        assert r.overall_confidence == 1.0

    def test_empty_days_raises(self):
        with pytest.raises(ValidationError):
            DayStrategyResponse(days=[], overall_confidence=0.8)

    @pytest.mark.parametrize("field_name", ["days", "overall_confidence"])
    def test_missing_required_fields(self, field_name: str):
        data: dict = {
            "days": [_make_payload(day_number=1).model_dump()],
            "overall_confidence": 0.8,
        }
        del data[field_name]
        with pytest.raises(ValidationError):
            DayStrategyResponse(**data)

    def test_json_round_trip(self):
        r = _make_response(num_days=3)
        raw_json = r.model_dump_json()
        restored = DayStrategyResponse.model_validate_json(raw_json)
        assert len(restored.days) == 3
        assert restored.overall_confidence == pytest.approx(r.overall_confidence)

    def test_budget_weights_in_response(self):
        """Ensure budget_weight is stored correctly in the response."""
        r = _make_response(num_days=3)
        for day in r.days:
            assert 0.0 <= day.budget_weight <= 2.0

    def test_no_budget_string_fields_in_response(self):
        """Response must have no currency strings — only numeric weights."""
        r = _make_response(num_days=3)
        raw = r.model_dump_json()
        # No currency symbols should appear in the schema output
        assert "budget_target_amount" not in raw
        assert "budget_target" not in raw.replace("budget_weight", "")

    def test_seven_day_response(self):
        themes = ["arrival", "exploration", "deep_dive", "relaxation",
                  "exploration", "relaxation", "departure"]
        intensities = ["light", "full", "moderate", "light",
                       "full", "light", "light"]
        weights = [0.3, 1.4, 1.0, 0.8, 1.5, 0.7, 0.3]
        payloads = [
            _make_payload(
                day_number=i + 1,
                theme=themes[i],
                intensity=intensities[i],
                budget_weight=weights[i],
            )
            for i in range(7)
        ]
        r = DayStrategyResponse(days=payloads, overall_confidence=0.88)
        assert len(r.days) == 7
        assert sum(d.budget_weight for d in r.days) == pytest.approx(6.0)
