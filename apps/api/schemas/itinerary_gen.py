"""
ItineraryLLMResponse — Phase 6D.

Pydantic schema for the structured JSON the LLM must produce when
processing an itinerary_gen_v1 prompt.

Budget design:
  * There is NO cost field anywhere in this schema.
    The LLM is structurally prevented from providing cost values.
  * ItineraryGenerationService injects all costs from BudgetAllocation
    and TripDayPlan after the LLM response is validated.

Key invariants:
  * Every ItineraryActivityPayload must have: sequence ≥ 1,
    activity_type (valid ActivityType, case-insensitive), title,
    description (no cost values), optional time in HH:MM.
  * sequence values within a day must be unique.
  * activities within a day must be sorted by sequence ascending.
  * days must be non-empty and sorted by day_number ascending.
  * overall_confidence ∈ [0.0, 1.0].
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from services.ai.itinerary.domain import ActivityType


# ---------------------------------------------------------------------------
# Sub-model: ItineraryActivityPayload (one element of a day's activities list)
# ---------------------------------------------------------------------------

class ItineraryActivityPayload(BaseModel):
    """
    Raw LLM payload for a single activity in a day's timeline.

    This is the per-element schema inside the `activities` array in each
    day in the LLM JSON. After validation it is converted to a
    GeneratedActivity domain object by ItineraryGenerationService,
    which also injects cost=Decimal("0").

    No cost field exists here. The LLM cannot provide cost values.
    """

    sequence:         int           = Field(..., ge=1, description="1-indexed within the day.")
    time:             Optional[str] = Field(
        default=None,
        pattern=r"^\d{2}:\d{2}$",
        description="Approximate start time HH:MM (e.g. '09:30'). Null if unknown.",
    )
    activity_type:    str           = Field(..., min_length=1, description="ActivityType enum value.")
    title:            str           = Field(..., min_length=1, max_length=200)
    description:      str           = Field(..., min_length=1, max_length=500)
    duration_minutes: Optional[int] = Field(default=None, ge=5, le=1440)
    location_name:    Optional[str] = Field(default=None, max_length=300)
    catalogue_ref:    Optional[str] = Field(
        default=None,
        description="Optional hint for downstream catalogue resolution. Informational only.",
    )

    @field_validator("activity_type")
    @classmethod
    def validate_activity_type(cls, v: str) -> str:
        """Ensure activity_type is a valid ActivityType value (case-insensitive)."""
        try:
            ActivityType(v.lower())
        except ValueError:
            valid = [e.value for e in ActivityType]
            raise ValueError(
                f"activity_type {v!r} is not valid. Must be one of: {valid}"
            )
        return v.lower()


# ---------------------------------------------------------------------------
# Sub-model: ItineraryDayPayload (one element of the `days` array)
# ---------------------------------------------------------------------------

class ItineraryDayPayload(BaseModel):
    """
    Raw LLM payload for a single day's itinerary.

    This is the per-element schema inside the `days` array in the LLM JSON.
    After validation it is converted to a GeneratedDay domain object by
    ItineraryGenerationService, which also injects date, theme, intensity,
    and all cost fields from BudgetAllocation / DayStrategy.

    No cost fields exist here. The LLM cannot provide cost values.
    """

    day_number:    int                           = Field(..., ge=1, description="1-indexed day.")
    title:         str                           = Field(..., min_length=1, max_length=200)
    activities:    list[ItineraryActivityPayload] = Field(..., min_length=1)
    hotel_name:    Optional[str]                  = Field(default=None, max_length=200)
    hotel_zone:    Optional[str]                  = Field(default=None, max_length=150)
    meals_summary: list[str]                     = Field(default_factory=list)
    ai_notes:      Optional[str]                  = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def activities_must_be_valid(self) -> "ItineraryDayPayload":
        """
        Validate that:
        1. sequence values are unique within this day.
        2. activities are sorted by sequence ascending.
        """
        seqs = [a.sequence for a in self.activities]

        # Uniqueness check
        if len(seqs) != len(set(seqs)):
            raise ValueError(
                f"Day {self.day_number}: duplicate sequence values found: {seqs}. "
                "Each activity must have a unique sequence number."
            )

        # Sort order check
        if seqs != sorted(seqs):
            raise ValueError(
                f"Day {self.day_number}: activities must be ordered by sequence. "
                f"Got: {seqs}"
            )

        return self


# ---------------------------------------------------------------------------
# ItineraryLLMResponse — the top-level LLM output schema
# ---------------------------------------------------------------------------

class ItineraryLLMResponse(BaseModel):
    """
    Structured JSON response produced by the itinerary_gen_v1 prompt.

    The LLM must return a JSON object matching this schema.
    ItineraryGenerationService validates the raw string against this model,
    then converts it to the GeneratedItinerary domain object, injecting
    all costs from BudgetAllocation and TripDayPlan.

    Fields
    ------
    days
        Ordered list of per-day itineraries (one per travel day).
        Must be sorted by day_number ascending and non-empty.
    overall_confidence
        Aggregate LLM confidence ∈ [0.0, 1.0].
    planning_notes
        Optional free-text notes (tips, caveats). Informational only.
    """

    days:               list[ItineraryDayPayload] = Field(..., min_length=1)
    overall_confidence: float                     = Field(..., ge=0.0, le=1.0)
    planning_notes:     Optional[str]             = None

    @model_validator(mode="after")
    def days_must_be_ordered(self) -> "ItineraryLLMResponse":
        """Validate that days are ordered by day_number ascending."""
        nums = [d.day_number for d in self.days]
        if nums != sorted(nums):
            raise ValueError(
                f"ItineraryLLMResponse.days must be ordered by day_number. Got: {nums}"
            )
        return self
