"""
Itinerary domain schemas.

The itinerary is the primary AI output. Its structure drives both the
serialised JSONB in itineraries.day_plans and the SSE stream format.

Key design decisions (addressing Phase 1 JSONB review findings):

1. DayActivity (ordered timeline):
   The original design stored meals and attractions as flat arrays without
   ordering. DayActivity adds an explicit `time` and `sequence` field so
   the frontend can render a chronological timeline without sorting heuristics.

2. Transport on both ends:
   outbound_transport is the first leg (departure day).
   return_transport is the last leg (return day, if applicable).
   This avoids ambiguity about which day the transport belongs to.

3. Recommendation context captured:
   ItineraryResponse carries the full RecommendationContext so we can
   store it in itineraries.recommendation_context JSONB (new column
   recommended in the DB review).

4. Replanning fields:
   version, parent_itinerary_id (UUID, not SMALLINT), replan_trigger,
   and changed_constraints address the parent_version / replanning gap.

5. Generation metadata:
   GenerationMetadata captures token counts, model, latency — essential
   for cost tracking and regression detection.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Optional
from uuid import UUID

from pydantic import Field, model_validator

from schemas.base import APIBaseModel, MoneyAmount
from schemas.budget import BudgetAllocation
from schemas.enums import ReplanTrigger
from schemas.recommendations import (
    AttractionRecommendation,
    HotelRecommendation,
    RecommendationContext,
    RestaurantRecommendation,
)
from schemas.transport import TransportDecision


# ---------------------------------------------------------------------------
# Day activity timeline entry
# ---------------------------------------------------------------------------

class DayActivity(APIBaseModel):
    """
    A single timed item in a day's schedule.

    Activities are ordered by `sequence` (1-indexed). The frontend
    renders them as a chronological timeline.

    activity_type is an open string (not an enum) to allow the AI to
    introduce new types without schema migrations. Standard values:
      "transport_arrive", "transport_depart", "hotel_checkin",
      "hotel_checkout", "meal", "attraction", "free_time", "rest"
    """

    sequence: Annotated[int, Field(ge=1)]
    time: Optional[str] = Field(
        default=None,
        pattern=r"^\d{2}:\d{2}$",
        description="Approximate start time in HH:MM format.",
    )
    activity_type: str = Field(max_length=50)
    title: str = Field(max_length=200)
    description: str = Field(max_length=1000)
    duration_minutes: Optional[Annotated[int, Field(ge=5, le=1440)]] = None
    cost: Optional[Decimal] = Field(
        default=Decimal("0"),
        ge=Decimal("0"),
        description=(
            "Per-activity cost in INR. Phase 6D: always Decimal('0') — "
            "cost is tracked at day level, not per-activity."
        ),
    )
    location: Optional[str] = Field(default=None, max_length=500)
    notes: Optional[str] = Field(default=None, max_length=500)


# ---------------------------------------------------------------------------
# Day plan — one entry per trip day
# ---------------------------------------------------------------------------

class DayPlan(APIBaseModel):
    """
    Everything planned for a single day of the trip.

    Design rationale for separate fields vs one activities list:
    - hotel, meals, and attractions are typed schemas (with catalogue_id,
      scoring metadata, etc.) used for structured display components.
    - activities is the ORDERED TIMELINE that the frontend renders as a
      schedule view. It may reference the same items but at specific times.
    Both views are needed; neither replaces the other.
    """

    day: Annotated[int, Field(ge=1, description="Day number, 1-indexed.")]
    date: date
    title: str = Field(max_length=200)
    theme: str = Field(
        max_length=100,
        description="Short theme tag, e.g. 'arrival_and_settle', 'sightseeing', 'departure'.",
    )

    # Transport — only populated on days with a major leg
    transport: Optional[TransportDecision] = None

    # Accommodation — None on the last day if it's a departure day
    hotel: Optional[HotelRecommendation] = None

    # Meals (ordered: breakfast → lunch → dinner)
    meals: list[RestaurantRecommendation] = Field(default_factory=list)

    # Attractions (ordered by visit sequence)
    attractions: list[AttractionRecommendation] = Field(default_factory=list)

    # Ordered timeline (all events of the day in sequence)
    activities: list[DayActivity] = Field(default_factory=list)

    ai_notes: str = Field(
        max_length=2000,
        description="AI narrative for this day: what to expect, tips, context.",
    )

    estimated_daily_cost: Optional[Decimal] = Field(
        default=Decimal("0"),
        ge=Decimal("0"),
        description=(
            "Sum of all costs for this day (transport + hotel + meals + attractions). "
            "Phase 6D: may be Decimal('0') when per-day costs are not yet attributed."
        ),
    )

    @model_validator(mode="after")
    def activities_must_be_ordered(self) -> "DayPlan":
        if len(self.activities) > 1:
            sequences = [a.sequence for a in self.activities]
            if sequences != sorted(sequences):
                raise ValueError(
                    f"Day {self.day}: activities must be sorted by sequence. "
                    f"Got sequences: {sequences}"
                )
        return self


# ---------------------------------------------------------------------------
# Generation metadata
# ---------------------------------------------------------------------------

class GenerationMetadata(APIBaseModel):
    """
    Records the AI generation parameters and cost for this itinerary.
    Stored in itineraries.generation_meta JSONB.
    """

    model: str = Field(description="LLM model identifier, e.g. 'gpt-4o-mini'.")
    prompt_version: str = Field(description="Version tag of the Jinja2 templates used.")
    total_tokens: int = Field(ge=0)
    prompt_tokens: int = Field(ge=0)
    completion_tokens: int = Field(ge=0)
    latency_ms: int = Field(ge=0, description="Total wall-clock time for all LLM calls.")
    llm_calls: int = Field(ge=1, description="Number of LLM API calls made.")
    cost_usd: Optional[float] = Field(
        default=None,
        description="Estimated LLM cost in USD. None if cost tracking is disabled.",
    )


# ---------------------------------------------------------------------------
# Full itinerary response
# ---------------------------------------------------------------------------

class ItineraryResponse(APIBaseModel):
    """
    The complete AI-generated travel plan.

    Stored in the itineraries table:
    - day_plans → itineraries.day_plans (JSONB, validated by this schema)
    - recommendation_context → itineraries.recommendation_context (new JSONB column)
    - generation_meta → itineraries.generation_meta (JSONB)
    - All numeric columns → itineraries.transport_cost, accommodation_cost, etc.

    Versioning for replanning:
    - `version` starts at 1. Replanning increments it.
    - `parent_itinerary_id` references the previous version's itineraries.id
      (UUID, not a SMALLINT — this fixes the schema gap from the DB review).
    - `replan_trigger` and `changed_constraints` record what changed.
    """

    # Identity
    itinerary_id: UUID
    trip_id: UUID

    # Content
    day_plans: list[DayPlan] = Field(min_length=1)
    outbound_transport: TransportDecision
    return_transport: Optional[TransportDecision] = Field(
        default=None,
        description="Return journey. None for one-way trips.",
    )
    budget_allocation: BudgetAllocation

    # AI narrative
    ai_explanation: str = Field(
        max_length=5000,
        description="AI's overall explanation of routing, recommendation, and budget decisions.",
    )

    # Computed totals (denormalised for fast querying)
    total_cost_estimate: MoneyAmount
    transport_cost: MoneyAmount
    accommodation_cost: MoneyAmount
    food_cost: MoneyAmount
    activities_cost: MoneyAmount

    # Generation audit
    generation_meta: Optional[GenerationMetadata] = None

    # Recommendation context (for audit and replanning)
    recommendation_context: Optional[RecommendationContext] = Field(
        default=None,
        description=(
            "All candidates considered during recommendation. "
            "Stored in itineraries.recommendation_context for scoring improvement."
        ),
    )

    # Versioning / replanning
    version: Annotated[int, Field(ge=1)] = 1
    parent_itinerary_id: Optional[UUID] = Field(
        default=None,
        description="UUID of the previous itinerary version. None for the first version.",
    )
    replan_trigger: Optional[ReplanTrigger] = None
    changed_constraints: Optional[dict] = Field(
        default=None,
        description="Snapshot of what changed between this version and the parent.",
    )

    # Timestamps
    created_at: datetime

    @model_validator(mode="after")
    def validate_day_count(self) -> "ItineraryResponse":
        if len(self.day_plans) < 1:
            raise ValueError("Itinerary must contain at least one day plan.")
        days = [dp.day for dp in self.day_plans]
        expected = list(range(1, len(self.day_plans) + 1))
        if days != expected:
            raise ValueError(
                f"day_plans must be numbered sequentially starting from 1. "
                f"Got: {days}"
            )
        return self


class ItinerarySummary(APIBaseModel):
    """Compact read-only view for embedding in TripResponse."""

    itinerary_id: UUID
    version: int
    total_cost_estimate: MoneyAmount
    transport_cost: MoneyAmount
    accommodation_cost: MoneyAmount
    created_at: datetime
