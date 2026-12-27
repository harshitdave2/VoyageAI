"""
Unit tests for TripAnalysisResponse schema — Phase 6B.

Covers:
  PlanningDecisionPayload — field validation
  TripAnalysisResponse — happy path, field validators, edge cases
  Enum cross-validation (trip_style, activity_density, pacing)
  overall_confidence range enforcement
  priority_categories accepted as free-form string
  planning_notes optional
  Round-trip: JSON string → model_validate → fields correct
"""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from schemas.analysis import PlanningDecisionPayload, TripAnalysisResponse


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_payload(
    value: str = "cultural",
    confidence: float = 0.85,
    reason: str = "Many heritage sites.",
) -> dict:
    return {"value": value, "confidence": confidence, "reason": reason}


def _make_valid_response(**overrides) -> dict:
    base = {
        "trip_style": _make_payload("cultural"),
        "activity_density": _make_payload("moderate", 0.80),
        "pacing": _make_payload("balanced", 0.75),
        "hotel_zone_strategy": _make_payload("Old City quarter", 0.90, "Central for heritage."),
        "transport_strategy": _make_payload("auto-rickshaw + walk", 0.85, "Cheap and direct."),
        "food_strategy": _make_payload("vegetarian thali circuit", 0.88, "Matches diet."),
        "priority_categories": _make_payload("heritage, food, market", 0.82, "Top interests."),
        "overall_confidence": 0.84,
        "planning_notes": "Visit in winter for best weather.",
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------------------
# PlanningDecisionPayload
# ---------------------------------------------------------------------------

class TestPlanningDecisionPayload:
    def test_creation_happy_path(self):
        p = PlanningDecisionPayload(value="cultural", confidence=0.9, reason="Good reason.")
        assert p.value == "cultural"
        assert p.confidence == 0.9

    def test_confidence_zero_allowed(self):
        p = PlanningDecisionPayload(value="x", confidence=0.0, reason="r")
        assert p.confidence == 0.0

    def test_confidence_one_allowed(self):
        p = PlanningDecisionPayload(value="x", confidence=1.0, reason="r")
        assert p.confidence == 1.0

    def test_confidence_negative_raises(self):
        with pytest.raises(ValidationError):
            PlanningDecisionPayload(value="x", confidence=-0.01, reason="r")

    def test_confidence_above_one_raises(self):
        with pytest.raises(ValidationError):
            PlanningDecisionPayload(value="x", confidence=1.001, reason="r")

    def test_empty_value_raises(self):
        with pytest.raises(ValidationError):
            PlanningDecisionPayload(value="", confidence=0.5, reason="r")

    def test_empty_reason_raises(self):
        with pytest.raises(ValidationError):
            PlanningDecisionPayload(value="x", confidence=0.5, reason="")


# ---------------------------------------------------------------------------
# TripAnalysisResponse — happy path
# ---------------------------------------------------------------------------

class TestTripAnalysisResponseHappyPath:
    def test_creation_from_dict(self):
        data = _make_valid_response()
        r = TripAnalysisResponse.model_validate(data)
        assert r.trip_style.value == "cultural"
        assert r.activity_density.value == "moderate"
        assert r.pacing.value == "balanced"
        assert r.overall_confidence == 0.84

    def test_json_round_trip(self):
        data = _make_valid_response()
        json_str = json.dumps(data)
        r = TripAnalysisResponse.model_validate_json(json_str)
        assert r.trip_style.value == "cultural"
        assert r.planning_notes == "Visit in winter for best weather."

    def test_planning_notes_none_when_absent(self):
        data = _make_valid_response()
        del data["planning_notes"]
        r = TripAnalysisResponse.model_validate(data)
        assert r.planning_notes is None

    def test_planning_notes_explicit_null(self):
        data = _make_valid_response(planning_notes=None)
        r = TripAnalysisResponse.model_validate(data)
        assert r.planning_notes is None

    def test_hotel_zone_strategy_free_text(self):
        data = _make_valid_response()
        data["hotel_zone_strategy"] = _make_payload("Beachfront strip near Calangute")
        r = TripAnalysisResponse.model_validate(data)
        assert "Calangute" in r.hotel_zone_strategy.value

    def test_transport_strategy_free_text(self):
        data = _make_valid_response()
        data["transport_strategy"] = _make_payload("Metro + cab for night transfers")
        r = TripAnalysisResponse.model_validate(data)
        assert "Metro" in r.transport_strategy.value

    def test_priority_categories_comma_separated(self):
        data = _make_valid_response()
        data["priority_categories"] = _make_payload("heritage, beach, wildlife")
        r = TripAnalysisResponse.model_validate(data)
        assert "heritage" in r.priority_categories.value

    def test_overall_confidence_zero_allowed(self):
        data = _make_valid_response(overall_confidence=0.0)
        r = TripAnalysisResponse.model_validate(data)
        assert r.overall_confidence == 0.0

    def test_overall_confidence_one_allowed(self):
        data = _make_valid_response(overall_confidence=1.0)
        r = TripAnalysisResponse.model_validate(data)
        assert r.overall_confidence == 1.0


# ---------------------------------------------------------------------------
# TripAnalysisResponse — trip_style validation
# ---------------------------------------------------------------------------

class TestTripStyleValidation:
    @pytest.mark.parametrize("style", ["adventure", "cultural", "relaxed", "mixed", "business"])
    def test_valid_trip_styles(self, style: str):
        data = _make_valid_response()
        data["trip_style"] = _make_payload(style)
        r = TripAnalysisResponse.model_validate(data)
        assert r.trip_style.value == style

    def test_invalid_trip_style_raises(self):
        data = _make_valid_response()
        data["trip_style"] = _make_payload("extreme_sports")
        with pytest.raises(ValidationError):
            TripAnalysisResponse.model_validate(data)

    def test_trip_style_case_insensitive(self):
        """Validator should accept uppercase (lowercases internally)."""
        data = _make_valid_response()
        data["trip_style"] = _make_payload("CULTURAL")
        # The validator calls value.lower() before TripStyle(), so this should pass
        r = TripAnalysisResponse.model_validate(data)
        assert r.trip_style.value == "CULTURAL"  # raw value preserved; validator only checks enum

    def test_trip_style_empty_value_raises(self):
        data = _make_valid_response()
        data["trip_style"] = _make_payload("")
        with pytest.raises(ValidationError):
            TripAnalysisResponse.model_validate(data)


# ---------------------------------------------------------------------------
# TripAnalysisResponse — activity_density validation
# ---------------------------------------------------------------------------

class TestActivityDensityValidation:
    @pytest.mark.parametrize("density", ["sparse", "moderate", "dense"])
    def test_valid_densities(self, density: str):
        data = _make_valid_response()
        data["activity_density"] = _make_payload(density)
        r = TripAnalysisResponse.model_validate(data)
        assert r.activity_density.value == density

    def test_invalid_density_raises(self):
        data = _make_valid_response()
        data["activity_density"] = _make_payload("extreme")
        with pytest.raises(ValidationError):
            TripAnalysisResponse.model_validate(data)


# ---------------------------------------------------------------------------
# TripAnalysisResponse — pacing validation
# ---------------------------------------------------------------------------

class TestPacingValidation:
    @pytest.mark.parametrize("pacing", ["leisurely", "balanced", "intensive"])
    def test_valid_pacing(self, pacing: str):
        data = _make_valid_response()
        data["pacing"] = _make_payload(pacing)
        r = TripAnalysisResponse.model_validate(data)
        assert r.pacing.value == pacing

    def test_invalid_pacing_raises(self):
        data = _make_valid_response()
        data["pacing"] = _make_payload("frantic")
        with pytest.raises(ValidationError):
            TripAnalysisResponse.model_validate(data)


# ---------------------------------------------------------------------------
# TripAnalysisResponse — missing required fields
# ---------------------------------------------------------------------------

class TestMissingRequiredFields:
    @pytest.mark.parametrize("field", [
        "trip_style",
        "activity_density",
        "pacing",
        "hotel_zone_strategy",
        "transport_strategy",
        "food_strategy",
        "priority_categories",
        "overall_confidence",
    ])
    def test_missing_field_raises(self, field: str):
        data = _make_valid_response()
        del data[field]
        with pytest.raises(ValidationError):
            TripAnalysisResponse.model_validate(data)


# ---------------------------------------------------------------------------
# TripAnalysisResponse — overall_confidence range
# ---------------------------------------------------------------------------

class TestOverallConfidenceValidation:
    def test_negative_raises(self):
        data = _make_valid_response(overall_confidence=-0.01)
        with pytest.raises(ValidationError):
            TripAnalysisResponse.model_validate(data)

    def test_above_one_raises(self):
        data = _make_valid_response(overall_confidence=1.01)
        with pytest.raises(ValidationError):
            TripAnalysisResponse.model_validate(data)

    def test_exactly_zero_ok(self):
        data = _make_valid_response(overall_confidence=0.0)
        r = TripAnalysisResponse.model_validate(data)
        assert r.overall_confidence == 0.0

    def test_exactly_one_ok(self):
        data = _make_valid_response(overall_confidence=1.0)
        r = TripAnalysisResponse.model_validate(data)
        assert r.overall_confidence == 1.0
