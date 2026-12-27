"""
DayStrategyResponse — Phase 6C.

Pydantic schema for the structured JSON the LLM must produce when
processing a day_strategy_v1 prompt.

Budget design:
  * The LLM provides budget_weight ∈ [0.0, 2.0] — a relative spending weight
    for the day (1.0 = average day, 0.5 = lighter, 1.5 = heavier).
  * The LLM does NOT compute budget amounts or perform arithmetic.
  * DayStrategyService uses budget_weight values together with the
    BudgetAllocation to deterministically compute budget_target_amount
    for each DayStrategy in the domain layer.

Key invariants:
  * Every DayStrategyPayload must have: day_number, theme, intensity,
    focus_categories (non-empty), budget_weight ∈ [0.0, 2.0],
    confidence ∈ [0, 1], reason.
  * theme must be a valid DayTheme value (case-insensitive).
  * intensity must be a valid DayIntensity value (case-insensitive).
  * days must be non-empty and ordered by day_number ascending.
  * overall_confidence ∈ [0.0, 1.0].
"""

from __future__ import annotations

from typing import Annotated, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from services.ai.day_strategy.domain import DayIntensity, DayTheme


# ---------------------------------------------------------------------------
# Sub-model: DayStrategyPayload (one element of the `days` array)
# ---------------------------------------------------------------------------

class DayStrategyPayload(BaseModel):
    """
    Raw LLM payload for a single day's strategy.

    This is the per-element schema inside the `days` array in the LLM JSON.
    After validation it is converted to a DayStrategy domain object by
    DayStrategyService, which also computes budget_target_amount.

    Budget note
    -----------
    The LLM provides budget_weight (a relative weight, no units, no currency).
    All INR amounts are computed by the service from BudgetAllocation data.
    """

    day_number:       int   = Field(..., ge=1, description="1-indexed day position.")
    theme:            str   = Field(..., min_length=1, description="Day theme (see DayTheme enum).")
    intensity:        str   = Field(..., min_length=1, description="Day intensity (see DayIntensity enum).")
    focus_categories: list[str] = Field(..., description="Attraction categories to prioritise.")
    budget_weight:    float = Field(
        ..., ge=0.0, le=2.0,
        description=(
            "Relative spending weight for this day [0.0, 2.0]. "
            "1.0 = average day. 0.5 = lighter (arrival/departure). "
            "1.5 = heavier (full exploration day). "
            "DO NOT include currency amounts — the backend computes those."
        ),
    )
    confidence:       float = Field(..., ge=0.0, le=1.0, description="Agent confidence [0, 1].")
    reason:           str   = Field(..., min_length=1, description="Justification for this day's plan.")

    @field_validator("theme")
    @classmethod
    def validate_theme(cls, v: str) -> str:
        """Ensure theme is a valid DayTheme value."""
        try:
            DayTheme(v.lower())
        except ValueError:
            valid = [e.value for e in DayTheme]
            raise ValueError(
                f"theme {v!r} is not valid. Must be one of: {valid}"
            )
        return v.lower()

    @field_validator("intensity")
    @classmethod
    def validate_intensity(cls, v: str) -> str:
        """Ensure intensity is a valid DayIntensity value."""
        try:
            DayIntensity(v.lower())
        except ValueError:
            valid = [e.value for e in DayIntensity]
            raise ValueError(
                f"intensity {v!r} is not valid. Must be one of: {valid}"
            )
        return v.lower()

    @field_validator("focus_categories")
    @classmethod
    def validate_focus_categories(cls, v: list[str]) -> list[str]:
        """focus_categories must be a non-empty list of non-blank strings."""
        stripped = [c.strip() for c in v if c.strip()]
        if not stripped:
            raise ValueError("focus_categories must contain at least one non-blank entry.")
        return stripped


# ---------------------------------------------------------------------------
# DayStrategyResponse — the top-level LLM output schema
# ---------------------------------------------------------------------------

class DayStrategyResponse(BaseModel):
    """
    Structured JSON response produced by the day_strategy_v1 prompt.

    The LLM must return a JSON object matching this schema. DayStrategyService
    validates the raw string, then converts it to the TripDayPlan domain object,
    computing budget_target_amount for each day from BudgetAllocation.

    Fields
    ------
    days
        Ordered list of per-day strategies (one per travel day).
        Must be sorted by day_number ascending and non-empty.
    overall_confidence
        Aggregate confidence across all day decisions ∈ [0.0, 1.0].
    planning_notes
        Optional free-text notes (tips, caveats). Informational only.
    """

    days:               list[DayStrategyPayload] = Field(..., min_length=1)
    overall_confidence: Annotated[float, Field(ge=0.0, le=1.0)]
    planning_notes:     Optional[str] = None

    @model_validator(mode="after")
    def days_must_be_ordered(self) -> "DayStrategyResponse":
        """Validate that days are ordered by day_number ascending."""
        nums = [d.day_number for d in self.days]
        if nums != sorted(nums):
            raise ValueError(
                f"DayStrategyResponse.days must be ordered by day_number. Got: {nums}"
            )
        return self
