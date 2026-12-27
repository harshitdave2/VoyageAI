"""
TripAnalysisResponse — Phase 6B.

Pydantic schema for the structured JSON response the LLM must produce
when processing a trip_analysis_v1 prompt.

This schema is the contract between the prompt template and the
TripAnalysisService. The validator rejects any response that does not
satisfy all field constraints before the service converts it to a
TripAnalysis domain object.

Key invariants:
  * Every PlanningDecisionPayload has value, confidence ∈ [0.0, 1.0], reason.
  * trip_style must be one of the TripStyle enum values (case-insensitive).
  * activity_density must be one of the ActivityDensity enum values.
  * pacing must be one of the PacingStyle enum values.
  * overall_confidence ∈ [0.0, 1.0].
  * priority_categories is a list of 1–5 non-empty strings.
"""

from __future__ import annotations

from typing import Annotated, Optional

from pydantic import BaseModel, Field, field_validator

from services.ai.analysis.domain import ActivityDensity, PacingStyle, TripStyle


# ---------------------------------------------------------------------------
# Sub-model: PlanningDecisionPayload
# ---------------------------------------------------------------------------

class PlanningDecisionPayload(BaseModel):
    """
    Raw LLM payload for a single planning decision.

    This mirrors PlanningDecision in the domain layer but uses
    `value: str` so any decision type can be handled uniformly
    before domain conversion.
    """

    value:      str   = Field(..., min_length=1, description="The chosen value.")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence [0, 1].")
    reason:     str   = Field(..., min_length=1, description="Justification.")


# ---------------------------------------------------------------------------
# TripAnalysisResponse — the top-level LLM output schema
# ---------------------------------------------------------------------------

class TripAnalysisResponse(BaseModel):
    """
    Structured JSON response produced by the trip_analysis_v1 prompt.

    The LLM must return a JSON object matching this exact schema.
    TripAnalysisService validates the raw string against this model,
    then converts it to the TripAnalysis domain object.

    Fields
    ------
    trip_style
        Overall character of the trip (validated against TripStyle enum).
    activity_density
        Daily activity count target (validated against ActivityDensity enum).
    pacing
        Day rhythm (validated against PacingStyle enum).
    hotel_zone_strategy
        Where to base the traveler within the destination.
    transport_strategy
        How to move within the destination.
    food_strategy
        Approach to dining aligned with budget and dietary constraints.
    priority_categories
        1–5 attraction categories to prioritise (e.g. ["heritage", "food"]).
    overall_confidence
        Aggregate confidence across all decisions ∈ [0.0, 1.0].
    planning_notes
        Optional free-text notes (weather, caveats, tips). Informational only.
    """

    trip_style:          PlanningDecisionPayload
    activity_density:    PlanningDecisionPayload
    pacing:              PlanningDecisionPayload
    hotel_zone_strategy: PlanningDecisionPayload
    transport_strategy:  PlanningDecisionPayload
    food_strategy:       PlanningDecisionPayload
    priority_categories: PlanningDecisionPayload
    overall_confidence:  Annotated[float, Field(ge=0.0, le=1.0)]
    planning_notes:      Optional[str] = None

    @field_validator("trip_style")
    @classmethod
    def validate_trip_style(cls, v: PlanningDecisionPayload) -> PlanningDecisionPayload:
        """Ensure trip_style.value is a valid TripStyle."""
        try:
            TripStyle(v.value.lower())
        except ValueError:
            valid = [e.value for e in TripStyle]
            raise ValueError(
                f"trip_style.value {v.value!r} is not valid. "
                f"Must be one of: {valid}"
            )
        return v

    @field_validator("activity_density")
    @classmethod
    def validate_activity_density(cls, v: PlanningDecisionPayload) -> PlanningDecisionPayload:
        """Ensure activity_density.value is a valid ActivityDensity."""
        try:
            ActivityDensity(v.value.lower())
        except ValueError:
            valid = [e.value for e in ActivityDensity]
            raise ValueError(
                f"activity_density.value {v.value!r} is not valid. "
                f"Must be one of: {valid}"
            )
        return v

    @field_validator("pacing")
    @classmethod
    def validate_pacing(cls, v: PlanningDecisionPayload) -> PlanningDecisionPayload:
        """Ensure pacing.value is a valid PacingStyle."""
        try:
            PacingStyle(v.value.lower())
        except ValueError:
            valid = [e.value for e in PacingStyle]
            raise ValueError(
                f"pacing.value {v.value!r} is not valid. "
                f"Must be one of: {valid}"
            )
        return v
