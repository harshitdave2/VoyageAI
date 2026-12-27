"""
Tests for Phase 6D LLM response schema.

Covers ItineraryActivityPayload, ItineraryDayPayload, ItineraryLLMResponse:
  - Valid minimal and full responses
  - activity_type validation (enum, case-insensitive)
  - time format validation
  - sequence uniqueness and ordering within day
  - days ordering by day_number
  - overall_confidence bounds
  - Empty collections rejected
  - Field length limits
  - No cost fields exist
  - planning_notes and ai_notes optional
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from pydantic import ValidationError

from schemas.itinerary_gen import (
    ItineraryActivityPayload,
    ItineraryDayPayload,
    ItineraryLLMResponse,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_activity_data(
    *,
    sequence: int = 1,
    time: str | None = "09:00",
    activity_type: str = "attraction",
    title: str = "Taj Mahal",
    description: str = "Visit the iconic monument.",
    duration_minutes: int | None = 120,
    location_name: str | None = "Agra",
    catalogue_ref: str | None = "taj_mahal",
) -> dict[str, Any]:
    return {
        "sequence": sequence,
        "time": time,
        "activity_type": activity_type,
        "title": title,
        "description": description,
        "duration_minutes": duration_minutes,
        "location_name": location_name,
        "catalogue_ref": catalogue_ref,
    }


def make_day_data(
    *,
    day_number: int = 1,
    title: str = "Arrival in Goa",
    activities: list[dict] | None = None,
    hotel_name: str | None = "Taj Hotel",
    hotel_zone: str | None = "North Goa",
    meals_summary: list[str] | None = None,
    ai_notes: str | None = "Relax and settle in.",
) -> dict[str, Any]:
    if activities is None:
        activities = [
            make_activity_data(sequence=1, activity_type="transport_arrive", title="Arrive"),
            make_activity_data(sequence=2, activity_type="hotel_checkin", title="Check in"),
        ]
    return {
        "day_number": day_number,
        "title": title,
        "activities": activities,
        "hotel_name": hotel_name,
        "hotel_zone": hotel_zone,
        "meals_summary": meals_summary or ["Dinner at hotel"],
        "ai_notes": ai_notes,
    }


def make_response_data(
    *,
    days: list[dict] | None = None,
    overall_confidence: float = 0.88,
    planning_notes: str | None = "Visit between October and February.",
) -> dict[str, Any]:
    if days is None:
        days = [make_day_data(day_number=1)]
    return {
        "days": days,
        "overall_confidence": overall_confidence,
        "planning_notes": planning_notes,
    }


# ===========================================================================
# ItineraryActivityPayload
# ===========================================================================

class TestItineraryActivityPayload:
    def test_valid_minimal(self):
        data = {"sequence": 1, "activity_type": "attraction", "title": "Test", "description": "Desc."}
        act = ItineraryActivityPayload.model_validate(data)
        assert act.sequence == 1
        assert act.activity_type == "attraction"

    def test_all_valid_activity_types(self):
        valid_types = [
            "transport_arrive", "transport_depart", "hotel_checkin", "hotel_checkout",
            "attraction", "meal", "free_time", "rest",
        ]
        for t in valid_types:
            act = ItineraryActivityPayload.model_validate(
                {"sequence": 1, "activity_type": t, "title": "T", "description": "D."}
            )
            assert act.activity_type == t

    def test_activity_type_case_insensitive(self):
        """Validator normalises to lowercase."""
        act = ItineraryActivityPayload.model_validate(
            {"sequence": 1, "activity_type": "ATTRACTION", "title": "T", "description": "D."}
        )
        assert act.activity_type == "attraction"

    def test_mixed_case_normalised(self):
        act = ItineraryActivityPayload.model_validate(
            {"sequence": 1, "activity_type": "Hotel_Checkin", "title": "T", "description": "D."}
        )
        assert act.activity_type == "hotel_checkin"

    def test_invalid_activity_type_rejected(self):
        with pytest.raises(ValidationError, match="activity_type"):
            ItineraryActivityPayload.model_validate(
                {"sequence": 1, "activity_type": "shopping", "title": "T", "description": "D."}
            )

    def test_valid_time_format(self):
        act = ItineraryActivityPayload.model_validate(
            {"sequence": 1, "activity_type": "meal", "title": "Lunch", "description": "D.",
             "time": "13:30"}
        )
        assert act.time == "13:30"

    def test_invalid_time_format_rejected(self):
        """Single-digit hour without leading zero fails pattern."""
        with pytest.raises(ValidationError):
            ItineraryActivityPayload.model_validate(
                {"sequence": 1, "activity_type": "meal", "title": "L", "description": "D.",
                 "time": "9:30"}
            )

    def test_time_none_allowed(self):
        act = ItineraryActivityPayload.model_validate(
            {"sequence": 1, "activity_type": "attraction", "title": "T", "description": "D.",
             "time": None}
        )
        assert act.time is None

    def test_sequence_must_be_ge_1(self):
        with pytest.raises(ValidationError):
            ItineraryActivityPayload.model_validate(
                {"sequence": 0, "activity_type": "attraction", "title": "T", "description": "D."}
            )

    def test_title_too_long_rejected(self):
        with pytest.raises(ValidationError):
            ItineraryActivityPayload.model_validate(
                {"sequence": 1, "activity_type": "attraction",
                 "title": "x" * 201, "description": "D."}
            )

    def test_description_too_long_rejected(self):
        with pytest.raises(ValidationError):
            ItineraryActivityPayload.model_validate(
                {"sequence": 1, "activity_type": "attraction",
                 "title": "T", "description": "x" * 501}
            )

    def test_no_cost_field_exists(self):
        """Schema must not have a cost field at all."""
        act = ItineraryActivityPayload.model_validate(
            {"sequence": 1, "activity_type": "attraction", "title": "T", "description": "D."}
        )
        assert not hasattr(act, "cost")
        assert not hasattr(act, "price")

    def test_catalogue_ref_optional(self):
        act = ItineraryActivityPayload.model_validate(
            {"sequence": 1, "activity_type": "attraction", "title": "T", "description": "D."}
        )
        assert act.catalogue_ref is None

    def test_catalogue_ref_accepted(self):
        act = ItineraryActivityPayload.model_validate(
            {"sequence": 1, "activity_type": "attraction", "title": "T", "description": "D.",
             "catalogue_ref": "taj_mahal"}
        )
        assert act.catalogue_ref == "taj_mahal"


# ===========================================================================
# ItineraryDayPayload
# ===========================================================================

class TestItineraryDayPayload:
    def test_valid_day(self):
        day = ItineraryDayPayload.model_validate(make_day_data())
        assert day.day_number == 1
        assert len(day.activities) == 2

    def test_empty_activities_rejected(self):
        data = make_day_data(activities=[])
        with pytest.raises(ValidationError):
            ItineraryDayPayload.model_validate(data)

    def test_duplicate_sequences_rejected(self):
        acts = [
            make_activity_data(sequence=1, activity_type="transport_arrive"),
            make_activity_data(sequence=1, activity_type="hotel_checkin"),  # same sequence!
        ]
        data = make_day_data(activities=acts)
        with pytest.raises(ValidationError, match="duplicate"):
            ItineraryDayPayload.model_validate(data)

    def test_unsorted_sequences_rejected(self):
        acts = [
            make_activity_data(sequence=2, activity_type="hotel_checkin"),
            make_activity_data(sequence=1, activity_type="transport_arrive"),
        ]
        data = make_day_data(activities=acts)
        with pytest.raises(ValidationError, match="ordered"):
            ItineraryDayPayload.model_validate(data)

    def test_sorted_sequences_accepted(self):
        acts = [
            make_activity_data(sequence=1, activity_type="transport_arrive"),
            make_activity_data(sequence=2, activity_type="hotel_checkin"),
            make_activity_data(sequence=3, activity_type="meal", title="Dinner"),
        ]
        day = ItineraryDayPayload.model_validate(make_day_data(activities=acts))
        seqs = [a.sequence for a in day.activities]
        assert seqs == [1, 2, 3]

    def test_hotel_name_optional(self):
        data = make_day_data(hotel_name=None)
        day = ItineraryDayPayload.model_validate(data)
        assert day.hotel_name is None

    def test_meals_summary_default_empty(self):
        data = {
            "day_number": 1,
            "title": "Day One",
            "activities": [make_activity_data(sequence=1)],
        }
        day = ItineraryDayPayload.model_validate(data)
        assert day.meals_summary == []

    def test_ai_notes_optional(self):
        data = make_day_data(ai_notes=None)
        day = ItineraryDayPayload.model_validate(data)
        assert day.ai_notes is None

    def test_no_cost_field_on_day(self):
        day = ItineraryDayPayload.model_validate(make_day_data())
        assert not hasattr(day, "cost")
        assert not hasattr(day, "daily_cost")
        assert not hasattr(day, "budget")


# ===========================================================================
# ItineraryLLMResponse
# ===========================================================================

class TestItineraryLLMResponse:
    def test_valid_minimal_response(self):
        data = make_response_data()
        resp = ItineraryLLMResponse.model_validate(data)
        assert len(resp.days) == 1
        assert resp.overall_confidence == pytest.approx(0.88)

    def test_valid_multi_day_response(self):
        days = [
            make_day_data(day_number=i, title=f"Day {i}")
            for i in range(1, 6)
        ]
        resp = ItineraryLLMResponse.model_validate(
            make_response_data(days=days, overall_confidence=0.9)
        )
        assert len(resp.days) == 5

    def test_empty_days_rejected(self):
        with pytest.raises(ValidationError):
            ItineraryLLMResponse.model_validate(make_response_data(days=[]))

    def test_days_must_be_ordered(self):
        days = [
            make_day_data(day_number=2, title="Day 2"),
            make_day_data(day_number=1, title="Day 1"),  # reversed
        ]
        with pytest.raises(ValidationError, match="day_number"):
            ItineraryLLMResponse.model_validate(make_response_data(days=days))

    def test_days_ordered_ascending_accepted(self):
        days = [
            make_day_data(day_number=1),
            make_day_data(day_number=2, title="Day Two"),
            make_day_data(day_number=3, title="Day Three"),
        ]
        resp = ItineraryLLMResponse.model_validate(make_response_data(days=days))
        nums = [d.day_number for d in resp.days]
        assert nums == [1, 2, 3]

    def test_overall_confidence_must_be_in_range(self):
        with pytest.raises(ValidationError):
            ItineraryLLMResponse.model_validate(make_response_data(overall_confidence=1.1))
        with pytest.raises(ValidationError):
            ItineraryLLMResponse.model_validate(make_response_data(overall_confidence=-0.1))

    def test_overall_confidence_boundary_values(self):
        r0 = ItineraryLLMResponse.model_validate(make_response_data(overall_confidence=0.0))
        assert r0.overall_confidence == 0.0
        r1 = ItineraryLLMResponse.model_validate(make_response_data(overall_confidence=1.0))
        assert r1.overall_confidence == 1.0

    def test_planning_notes_optional(self):
        resp = ItineraryLLMResponse.model_validate(
            make_response_data(planning_notes=None)
        )
        assert resp.planning_notes is None

    def test_planning_notes_accepted(self):
        resp = ItineraryLLMResponse.model_validate(
            make_response_data(planning_notes="Visit October to February.")
        )
        assert resp.planning_notes == "Visit October to February."

    def test_no_cost_field_on_response(self):
        resp = ItineraryLLMResponse.model_validate(make_response_data())
        assert not hasattr(resp, "cost")
        assert not hasattr(resp, "total_cost")
        assert not hasattr(resp, "budget")

    def test_json_round_trip(self):
        """Response survives JSON serialise → parse → validate."""
        data = make_response_data()
        resp = ItineraryLLMResponse.model_validate(data)
        json_str = resp.model_dump_json()
        data2 = json.loads(json_str)
        resp2 = ItineraryLLMResponse.model_validate(data2)
        assert resp2.overall_confidence == resp.overall_confidence
        assert len(resp2.days) == len(resp.days)
