"""
Development pipeline responses — Phase 9M-E.

Builds valid, schema-satisfying JSON strings for each LLM call in the
generation pipeline so that MockLLMProvider can complete the full
end-to-end flow in development without a real OpenAI key.

These are NOT test stubs — they are realistic, schema-valid responses
intended to drive the development runtime.  Each function returns a JSON
string that satisfies the corresponding Pydantic schema exactly:

  build_analysis_response()   → TripAnalysisResponse
  build_strategy_response()   → DayStrategyResponse   (num_days entries)
  build_itinerary_response()  → ItineraryLLMResponse  (num_days entries)

Usage::

    from services.ai.provider.dev_responses import build_pipeline_responses
    from services.ai.provider.mock import MockLLMProvider

    responses = build_pipeline_responses(num_days=5, destination="Paris")
    provider  = MockLLMProvider(responses=responses)

Design decisions
----------------
* Responses are generated from trip metadata (destination, num_days) so
  the output looks plausible rather than generic.
* Every required field is present.  No extra fields that would confuse
  the schema validator.
* Queue one response per stage in pipeline order.
"""

from __future__ import annotations

import json


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _decision(value: str, confidence: float = 0.85, reason: str = "") -> dict:
    """
    Build a PlanningDecisionPayload dict.

    All three required fields must be present:
      value      — the chosen option (str, min_length=1)
      confidence — confidence score [0.0, 1.0]
      reason     — free-text justification (str, min_length=1)
    """
    return {
        "value":      value,
        "confidence": confidence,
        "reason":     reason or f"Recommended strategy for {value}.",
    }


# ---------------------------------------------------------------------------
# TripAnalysisResponse
# ---------------------------------------------------------------------------

def build_analysis_response(destination: str = "the destination") -> str:
    """
    Return a JSON string satisfying TripAnalysisResponse.

    Required fields (all PlanningDecisionPayload):
      trip_style          — one of: adventure, cultural, relaxed, mixed, business
      activity_density    — one of: sparse, moderate, dense
      pacing              — one of: leisurely, balanced, intensive
      hotel_zone_strategy — free text
      transport_strategy  — free text
      food_strategy       — free text
      priority_categories — free text
      overall_confidence  — float [0.0, 1.0]
    Optional:
      planning_notes      — str | None
    """
    return json.dumps({
        "trip_style": _decision(
            "cultural",
            confidence=0.87,
            reason=f"{destination} offers rich cultural and heritage experiences.",
        ),
        "activity_density": _decision(
            "moderate",
            confidence=0.82,
            reason="Moderate density balances sightseeing with relaxation.",
        ),
        "pacing": _decision(
            "balanced",
            confidence=0.85,
            reason="Balanced pacing allows flexibility without feeling rushed.",
        ),
        "hotel_zone_strategy": _decision(
            f"Central {destination} — close to major attractions",
            confidence=0.88,
            reason="Staying centrally minimises transit time between sites.",
        ),
        "transport_strategy": _decision(
            "metro + walking for city centre; taxi for distant sites",
            confidence=0.83,
            reason="Public transit is efficient; taxis needed for outlying areas.",
        ),
        "food_strategy": _decision(
            "mix of local restaurants and mid-range dining",
            confidence=0.80,
            reason="Blend of authentic local cuisine and comfortable mid-range options.",
        ),
        "priority_categories": _decision(
            "heritage, art, food",
            confidence=0.86,
            reason="Top interests aligned with destination strengths.",
        ),
        "overall_confidence": 0.85,
        "planning_notes": (
            f"Best visited during shoulder season for fewer crowds. "
            f"{destination} has a range of experiences for all interests."
        ),
    })


# ---------------------------------------------------------------------------
# DayStrategyResponse
# ---------------------------------------------------------------------------

def build_strategy_response(num_days: int, destination: str = "the destination") -> str:
    """
    Return a JSON string satisfying DayStrategyResponse.

    Required top-level fields:
      days               — list[DayStrategyPayload], min_length=1, ordered by day_number
      overall_confidence — float [0.0, 1.0]
    Optional:
      planning_notes     — str | None

    Each DayStrategyPayload requires:
      day_number       — int >= 1
      theme            — one of: arrival, exploration, deep_dive, relaxation, departure, transit
      intensity        — one of: light, moderate, full
      focus_categories — list[str], min_length=1
      budget_weight    — float [0.0, 2.0]
      confidence       — float [0.0, 1.0]
      reason           — str, min_length=1
    """
    days = []
    for i in range(num_days):
        day_num = i + 1

        if day_num == 1:
            theme        = "arrival"
            intensity    = "light"
            weight       = 0.5
            focus        = ["hotel_checkin", "orientation", "meal"]
            reason       = f"Day 1: Arrival in {destination}; lighter schedule for settling in."
        elif day_num == num_days and num_days > 1:
            theme        = "departure"
            intensity    = "light"
            weight       = 0.5
            focus        = ["hotel_checkout", "transport_depart"]
            reason       = f"Day {day_num}: Departure day; pack and travel home."
        else:
            theme        = "exploration"
            intensity    = "moderate"
            weight       = 1.0
            focus        = ["heritage", "art", "food", "attraction"]
            reason       = f"Day {day_num}: Full exploration of {destination} highlights."

        days.append({
            "day_number":       day_num,
            "theme":            theme,
            "intensity":        intensity,
            "focus_categories": focus,
            "budget_weight":    weight,
            "confidence":       0.85,
            "reason":           reason,
        })

    return json.dumps({
        "days":               days,
        "overall_confidence": 0.85,
        "planning_notes":     f"Balanced {num_days}-day strategy for {destination}.",
    })


# ---------------------------------------------------------------------------
# ItineraryLLMResponse
# ---------------------------------------------------------------------------

def build_itinerary_response(num_days: int, destination: str = "the destination") -> str:
    """
    Return a JSON string satisfying ItineraryLLMResponse.

    Required top-level fields:
      days               — list[ItineraryDayPayload], min_length=1, ordered by day_number
      overall_confidence — float [0.0, 1.0]
    Optional:
      planning_notes     — str | None

    Each ItineraryDayPayload requires:
      day_number    — int >= 1
      title         — str, min_length=1
      activities    — list[ItineraryActivityPayload], min_length=1, ordered by sequence
    Optional:
      hotel_name, hotel_zone, meals_summary, ai_notes

    Each ItineraryActivityPayload requires:
      sequence       — int >= 1 (unique per day, ordered ascending)
      activity_type  — one of: transport_arrive, transport_depart, hotel_checkin,
                                hotel_checkout, attraction, meal, free_time, rest
      title          — str, min_length=1
      description    — str, min_length=1
    Optional:
      time, duration_minutes, location_name, catalogue_ref

    IMPORTANT: No cost/price/currency fields — schema does not allow them.
    """
    days = []

    for i in range(num_days):
        day_num = i + 1

        if day_num == 1:
            title = f"Arrival in {destination}"
            activities = [
                {
                    "sequence":      1,
                    "time":          "14:00",
                    "activity_type": "transport_arrive",
                    "title":         f"Arrive in {destination}",
                    "description":   (
                        f"Travel to {destination} by your chosen mode of transport. "
                        "Collect luggage and proceed to accommodation."
                    ),
                    "duration_minutes": 120,
                },
                {
                    "sequence":      2,
                    "time":          "16:30",
                    "activity_type": "hotel_checkin",
                    "title":         "Hotel Check-in",
                    "description":   (
                        "Check in to your hotel, freshen up, and get oriented "
                        "to the neighbourhood."
                    ),
                    "duration_minutes": 45,
                },
                {
                    "sequence":      3,
                    "time":          "19:00",
                    "activity_type": "meal",
                    "title":         "Welcome Dinner",
                    "description":   (
                        f"Enjoy a welcome dinner at a local restaurant near your hotel "
                        f"in {destination}. Try a signature dish of the region."
                    ),
                    "duration_minutes": 90,
                },
            ]
            hotel_name    = f"Central {destination} Hotel"
            hotel_zone    = f"City Centre, {destination}"
            meals_summary = ["Dinner: Local restaurant"]
            ai_notes      = "Keep the first evening relaxed after travel."

        elif day_num == num_days and num_days > 1:
            title = "Departure Day"
            activities = [
                {
                    "sequence":      1,
                    "time":          "08:00",
                    "activity_type": "meal",
                    "title":         "Final Breakfast",
                    "description":   "Enjoy a final breakfast at the hotel before checkout.",
                    "duration_minutes": 45,
                },
                {
                    "sequence":      2,
                    "time":          "10:00",
                    "activity_type": "hotel_checkout",
                    "title":         "Hotel Check-out",
                    "description":   (
                        "Complete hotel checkout, store luggage if needed, "
                        "and make final souvenir purchases."
                    ),
                    "duration_minutes": 30,
                },
                {
                    "sequence":      3,
                    "time":          "12:00",
                    "activity_type": "free_time",
                    "title":         "Last-Minute Exploration",
                    "description":   (
                        f"Use any remaining time for a final stroll through "
                        f"{destination} before heading to the transport terminal."
                    ),
                    "duration_minutes": 60,
                },
                {
                    "sequence":      4,
                    "time":          "14:00",
                    "activity_type": "transport_depart",
                    "title":         f"Depart {destination}",
                    "description":   (
                        f"Travel to the airport or station and board your "
                        f"return journey home."
                    ),
                    "duration_minutes": 90,
                },
            ]
            hotel_name    = None
            hotel_zone    = None
            meals_summary = ["Breakfast: Hotel"]
            ai_notes      = "Allow extra time for transport to the departure terminal."

        else:
            title = f"Exploring {destination} — Day {day_num}"
            activities = [
                {
                    "sequence":      1,
                    "time":          "08:30",
                    "activity_type": "meal",
                    "title":         "Breakfast",
                    "description":   "Start the day with breakfast at the hotel or a nearby café.",
                    "duration_minutes": 45,
                },
                {
                    "sequence":      2,
                    "time":          "09:30",
                    "activity_type": "attraction",
                    "title":         f"Morning Heritage Site",
                    "description":   (
                        f"Visit one of {destination}'s most celebrated heritage sites. "
                        "Explore the architecture, history, and cultural significance."
                    ),
                    "duration_minutes": 90,
                    "location_name": f"Heritage Quarter, {destination}",
                },
                {
                    "sequence":      3,
                    "time":          "11:30",
                    "activity_type": "free_time",
                    "title":         "Local Market Browse",
                    "description":   (
                        "Wander through a nearby local market. "
                        "Great opportunity for souvenirs and street snacks."
                    ),
                    "duration_minutes": 60,
                },
                {
                    "sequence":      4,
                    "time":          "13:00",
                    "activity_type": "meal",
                    "title":         "Lunch",
                    "description":   (
                        f"Lunch at a recommended local restaurant in {destination}. "
                        "Try a regional speciality."
                    ),
                    "duration_minutes": 75,
                },
                {
                    "sequence":      5,
                    "time":          "15:00",
                    "activity_type": "attraction",
                    "title":         "Afternoon Cultural Experience",
                    "description":   (
                        f"Afternoon visit to an art gallery, museum, or cultural venue "
                        f"in {destination}."
                    ),
                    "duration_minutes": 90,
                    "location_name": f"Arts District, {destination}",
                },
                {
                    "sequence":      6,
                    "time":          "19:30",
                    "activity_type": "meal",
                    "title":         "Dinner",
                    "description":   (
                        f"Evening dinner at a well-rated restaurant. "
                        f"Enjoy the nightlife ambience of {destination}."
                    ),
                    "duration_minutes": 90,
                },
            ]
            hotel_name    = f"Central {destination} Hotel"
            hotel_zone    = f"City Centre, {destination}"
            meals_summary = [
                "Breakfast: Hotel/café",
                "Lunch: Local restaurant",
                "Dinner: Restaurant",
            ]
            ai_notes = (
                f"Day {day_num} is a full exploration day. "
                "Adjust pace to match the group's energy level."
            )

        days.append({
            "day_number":    day_num,
            "title":         title,
            "activities":    activities,
            "hotel_name":    hotel_name,
            "hotel_zone":    hotel_zone,
            "meals_summary": meals_summary,
            "ai_notes":      ai_notes,
        })

    return json.dumps({
        "days":               days,
        "overall_confidence": 0.87,
        "planning_notes":     (
            f"This {num_days}-day itinerary covers the key highlights of {destination}. "
            "Activities are suggestions; adjust to personal interests on the day."
        ),
    })


# ---------------------------------------------------------------------------
# Public API — complete pipeline response queue
# ---------------------------------------------------------------------------

def build_pipeline_responses(num_days: int, destination: str = "the destination") -> list[str]:
    """
    Build the complete FIFO response queue for MockLLMProvider.

    Returns analysis, day strategy and itinerary in order.

    Parameters
    ----------
    num_days
        Number of travel days.  Controls the length of ``days`` arrays in
        DayStrategyResponse and ItineraryLLMResponse.
    destination
        Destination city name used to make narrative strings more realistic.
    """
    analysis = build_analysis_response(destination=destination)
    return [
        analysis,                                                   # attempt 1
        build_strategy_response(num_days, destination=destination),
        build_itinerary_response(num_days, destination=destination),
    ]
