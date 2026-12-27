"""
Itinerary Generation domain models — Phase 6D.

These models represent the *fully-scheduled itinerary* produced by
ItineraryGenerationService. They ARE itinerary models: days, activities,
hotels, meals, and costs.

They answer: "For each day of this trip, what does the traveller do,
when do they do it, and what does it cost?"

Type hierarchy (in dependency order):
  ActivityType       — enum of first-class timeline entry types
  DayCosts           — frozen dataclass: three cost buckets for one day
  GeneratedActivity  — a single timed entry in a day's timeline
  GeneratedDay       — all activities + costs for one day
  GeneratedItinerary — complete, immutable multi-day itinerary
  ItineraryGenerationLog — audit companion

Budget design:
  * GeneratedActivity.cost is ALWAYS Decimal("0") — cost is stored at the
    GeneratedDay level only, not per-activity (Phase 6D decision).
  * GeneratedDay.daily_cost_activities  ← DayStrategy.budget_target_amount
    GeneratedDay.daily_cost_hotel       ← BudgetAllocation.amount(HOTEL) / num_days
    GeneratedDay.daily_cost_food        ← BudgetAllocation.amount(FOOD)  / num_days
  * All cost arithmetic uses Decimal with ROUND_HALF_UP.
  * GeneratedDay.daily_cost_total and GeneratedItinerary.grand_total_cost
    are @property, never stored.

Design principles:
  * All enums are str+Enum — they serialise as their string value.
  * All Pydantic models are frozen — immutable after construction.
  * DayCosts is a frozen dataclass for lightweight internal use.
  * catalogue_ref on GeneratedActivity is informational only (Phase 6D decision).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator, model_validator


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class ActivityType(str, Enum):
    """
    First-class timeline entry types.

    transport_arrive  — arrival leg (flight/train landing, bus arriving)
    transport_depart  — departure leg (leaving the destination)
    hotel_checkin     — check-in at accommodation
    hotel_checkout    — check-out from accommodation
    attraction        — sightseeing, museum, monument, activity
    meal              — breakfast, lunch, dinner, or snack stop
    free_time         — unstructured leisure / exploration time
    rest              — rest period, spa, pool, downtime
    """
    TRANSPORT_ARRIVE = "transport_arrive"
    TRANSPORT_DEPART = "transport_depart"
    HOTEL_CHECKIN    = "hotel_checkin"
    HOTEL_CHECKOUT   = "hotel_checkout"
    ATTRACTION       = "attraction"
    MEAL             = "meal"
    FREE_TIME        = "free_time"
    REST             = "rest"


# ---------------------------------------------------------------------------
# DayCosts — lightweight internal container (not a domain result)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DayCosts:
    """
    Three deterministic cost buckets for a single day.

    All values are computed by ItineraryGenerationService from
    BudgetAllocation and DayStrategy — never from the LLM.

    activities
        From DayStrategy.budget_target_amount (weight-normalised, Phase 6C).
    hotel
        BudgetAllocation.amount(HOTEL) / num_days, rounded ROUND_HALF_UP.
    food
        BudgetAllocation.amount(FOOD) / num_days, rounded ROUND_HALF_UP.
    """
    activities: Decimal
    hotel:      Decimal
    food:       Decimal

    @property
    def total(self) -> Decimal:
        return self.activities + self.hotel + self.food


# ---------------------------------------------------------------------------
# GeneratedActivity — atomic timeline entry
# ---------------------------------------------------------------------------

class GeneratedActivity(BaseModel):
    """
    A single timed entry in a day's scheduled timeline.

    Cost design
    -----------
    cost is always Decimal("0") in Phase 6D — cost attribution is at the
    GeneratedDay level only (Phase 6D decision). A future phase may enrich
    this with per-activity costs via catalogue lookup.

    Fields
    ------
    sequence
        1-indexed position within the day's timeline. Unique per day.
    time
        Approximate start time in HH:MM format (e.g. "09:30"). None if unknown.
    activity_type
        One of ActivityType enum values.
    title
        Display name for this activity (≤ 200 chars).
    description
        Narrative description (≤ 500 chars). No cost values.
    duration_minutes
        Approximate duration. None if unknown.
    location_name
        Location or venue name. None if not applicable.
    cost
        Always Decimal("0") in Phase 6D. Never LLM-provided.
    catalogue_ref
        Optional hint from the LLM for downstream catalogue resolution.
        Informational only — not used for DB lookup in Phase 6D.
    """

    model_config = {"frozen": True}

    sequence:         int           = Field(..., ge=1)
    time:             Optional[str] = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    activity_type:    ActivityType
    title:            str           = Field(..., min_length=1, max_length=200)
    description:      str           = Field(..., min_length=1, max_length=500)
    duration_minutes: Optional[int] = Field(default=None, ge=5, le=1440)
    location_name:    Optional[str] = Field(default=None, max_length=300)
    cost:             Decimal        = Field(
        default=Decimal("0"),
        ge=Decimal("0"),
        description="Always Decimal('0') in Phase 6D. Cost is at day level.",
    )
    catalogue_ref:    Optional[str] = Field(
        default=None,
        description="Informational hint for downstream catalogue resolution. Not used in 6D.",
    )

    @field_validator("cost")
    @classmethod
    def cost_must_not_be_negative(cls, v: Decimal) -> Decimal:
        if v < Decimal("0"):
            raise ValueError("GeneratedActivity.cost cannot be negative.")
        return v

    def summary(self) -> str:
        """One-line human-readable activity summary."""
        time_str = f" @ {self.time}" if self.time else ""
        return f"[{self.sequence}]{time_str} {self.activity_type.value}: {self.title}"


# ---------------------------------------------------------------------------
# GeneratedDay — one day of the itinerary
# ---------------------------------------------------------------------------

class GeneratedDay(BaseModel):
    """
    Everything planned for a single day of the trip.

    Fields
    ------
    day_number
        1-indexed position in the trip. Day 1 = first travel day.
    date
        Calendar date for this day (departure_date + day_number - 1).
    title
        Human-readable day title from the LLM (e.g. "Arrival in Goa").
    theme
        DayTheme value from DayStrategy (not LLM-assigned).
    intensity
        DayIntensity value from DayStrategy (not LLM-assigned).
    activities
        Ordered tuple of GeneratedActivity, sorted by sequence ascending.
    hotel_name
        LLM-suggested hotel name (informational; ≤ 200 chars).
    hotel_zone
        LLM-suggested hotel zone string (informational; ≤ 150 chars).
    meals_summary
        LLM-provided list of meal descriptions (e.g. ["Breakfast: ...","Lunch: ..."]).
    daily_cost_activities
        From DayStrategy.budget_target_amount (Phase 6C computed).
    daily_cost_hotel
        BudgetAllocation.amount(HOTEL) / num_days — equal split all days.
    daily_cost_food
        BudgetAllocation.amount(FOOD) / num_days — equal split all days.
    ai_notes
        LLM-provided tips or caveats for this day (≤ 1000 chars).

    Properties
    ----------
    daily_cost_total
        Sum of the three cost buckets. Computed, never stored.
    """

    model_config = {"frozen": True}

    day_number:             int     = Field(..., ge=1)
    date:                   date
    title:                  str     = Field(..., min_length=1, max_length=200)
    theme:                  str     = Field(..., description="DayTheme.value from DayStrategy")
    intensity:              str     = Field(..., description="DayIntensity.value from DayStrategy")
    activities:             tuple[GeneratedActivity, ...] = Field(default_factory=tuple)
    hotel_name:             Optional[str] = Field(default=None, max_length=200)
    hotel_zone:             Optional[str] = Field(default=None, max_length=150)
    meals_summary:          list[str]     = Field(default_factory=list)
    daily_cost_activities:  Decimal       = Field(
        default=Decimal("0"), ge=Decimal("0"),
        description="From DayStrategy.budget_target_amount.",
    )
    daily_cost_hotel:       Decimal       = Field(
        default=Decimal("0"), ge=Decimal("0"),
        description="BudgetAllocation.amount(HOTEL) / num_days.",
    )
    daily_cost_food:        Decimal       = Field(
        default=Decimal("0"), ge=Decimal("0"),
        description="BudgetAllocation.amount(FOOD) / num_days.",
    )
    ai_notes:               Optional[str] = Field(default=None, max_length=1000)

    @field_validator("activities")
    @classmethod
    def activities_must_be_ordered(
        cls, v: tuple[GeneratedActivity, ...]
    ) -> tuple[GeneratedActivity, ...]:
        """Activities must be sorted by sequence ascending."""
        seqs = [a.sequence for a in v]
        if seqs != sorted(seqs):
            raise ValueError(
                f"GeneratedDay.activities must be ordered by sequence. Got: {seqs}"
            )
        return v

    @property
    def daily_cost_total(self) -> Decimal:
        """Sum of activities + hotel + food costs. Never stored."""
        return self.daily_cost_activities + self.daily_cost_hotel + self.daily_cost_food

    def summary(self) -> str:
        """One-line human-readable day summary."""
        return (
            f"Day {self.day_number} ({self.date}): {self.title} "
            f"[{self.theme}/{self.intensity}] "
            f"₹{self.daily_cost_total:.0f} "
            f"({len(self.activities)} activities)"
        )


# ---------------------------------------------------------------------------
# GeneratedItinerary — complete, immutable multi-day itinerary
# ---------------------------------------------------------------------------

class GeneratedItinerary(BaseModel):
    """
    The complete, immutable result of the Itinerary Generation Agent.

    Consumed by:
      - Itinerary Orchestrator / API endpoint (store + stream)
      - schemas/itinerary.py ItineraryResponse (serialisation layer)

    Cost design
    -----------
    Five top-level cost categories:
      total_cost_activities  = Σ GeneratedDay.daily_cost_activities
      total_cost_hotel       = Σ GeneratedDay.daily_cost_hotel
      total_cost_food        = Σ GeneratedDay.daily_cost_food
      total_cost_transport   = BudgetAllocation.amount(TRANSPORT)   (trip-level)
      total_cost_misc        = BudgetAllocation.amount(MISC)        (trip-level)

    grand_total_cost is a @property — computed, never stored.

    Fields
    ------
    itinerary_id
        Unique identifier for this generation run (UUID4).
    trip_id
        Trip identifier from PlanningContext (may be None for anonymous).
    destination_city / origin_city
        From PlanningContext.
    num_days
        Total trip length.
    days
        Ordered tuple of GeneratedDay, one per day (1-indexed, contiguous).
    overall_confidence
        LLM-reported aggregate confidence ∈ [0.0, 1.0].
    total_cost_* fields
        Deterministic cost category totals (Decimal, INR).
    planning_notes
        Optional free-text LLM notes.
    context_version
        PlanningContext schema version.
    created_at
        UTC timestamp.
    metadata
        Caller annotations: prompt_name, prompt_version, analysis_id, plan_id.
    """

    model_config = {"frozen": True}

    itinerary_id:           UUID     = Field(default_factory=uuid4)
    trip_id:                Optional[str] = None
    destination_city:       str
    origin_city:            str
    num_days:               int      = Field(..., ge=1)
    days:                   tuple[GeneratedDay, ...] = Field(default_factory=tuple)
    overall_confidence:     float    = Field(..., ge=0.0, le=1.0)
    total_cost_activities:  Decimal  = Field(default=Decimal("0"), ge=Decimal("0"))
    total_cost_hotel:       Decimal  = Field(default=Decimal("0"), ge=Decimal("0"))
    total_cost_food:        Decimal  = Field(default=Decimal("0"), ge=Decimal("0"))
    total_cost_transport:   Decimal  = Field(default=Decimal("0"), ge=Decimal("0"))
    total_cost_misc:        Decimal  = Field(default=Decimal("0"), ge=Decimal("0"))
    planning_notes:         Optional[str] = None
    context_version:        str      = "1.0"
    created_at:             datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc)
    )
    metadata:               dict[str, Any] = Field(default_factory=dict)

    @field_validator("days")
    @classmethod
    def days_must_be_ordered(
        cls, v: tuple[GeneratedDay, ...]
    ) -> tuple[GeneratedDay, ...]:
        """Days must be in ascending day_number order."""
        nums = [d.day_number for d in v]
        if nums != sorted(nums):
            raise ValueError(
                f"GeneratedItinerary.days must be ordered by day_number. Got: {nums}"
            )
        return v

    @model_validator(mode="after")
    def days_count_must_match_num_days(self) -> "GeneratedItinerary":
        """len(days) must equal num_days."""
        if len(self.days) != self.num_days:
            raise ValueError(
                f"GeneratedItinerary.days has {len(self.days)} entries "
                f"but num_days={self.num_days}."
            )
        return self

    @property
    def grand_total_cost(self) -> Decimal:
        """Sum of all five cost categories. Computed, never stored."""
        return (
            self.total_cost_activities
            + self.total_cost_hotel
            + self.total_cost_food
            + self.total_cost_transport
            + self.total_cost_misc
        )

    @property
    def is_complete(self) -> bool:
        """True if the itinerary has exactly num_days day plans."""
        return len(self.days) == self.num_days

    def get_day(self, day_number: int) -> Optional[GeneratedDay]:
        """Return the GeneratedDay for a given 1-indexed day, or None."""
        for d in self.days:
            if d.day_number == day_number:
                return d
        return None

    def summary(self) -> str:
        """One-line human-readable itinerary summary."""
        return (
            f"{self.origin_city} → {self.destination_city}: "
            f"{self.num_days}-day itinerary, "
            f"₹{self.grand_total_cost:.0f} total, "
            f"confidence={self.overall_confidence:.0%}"
        )


# ---------------------------------------------------------------------------
# ItineraryGenerationLog — audit companion
# ---------------------------------------------------------------------------

class ItineraryGenerationLog(BaseModel):
    """
    Immutable audit log for an ItineraryGenerationService run.

    Mirrors PlanningDecisionLog / DayStrategyLog exactly.

    Stores:
      - LLM provider metadata (model, latency, token usage)
      - Retry information
      - Timestamps
    """

    model_config = {"frozen": True}

    log_id:             UUID     = Field(default_factory=uuid4)
    itinerary_id:       UUID
    trip_id:            Optional[str] = None
    overall_confidence: float    = Field(..., ge=0.0, le=1.0)
    retry_count:        int      = Field(default=0, ge=0)
    prompt_version:     str      = "itinerary_gen_v1"
    llm_model:          Optional[str]   = None
    latency_ms:         Optional[float] = None
    prompt_tokens:      Optional[int]   = None
    completion_tokens:  Optional[int]   = None
    created_at:         datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc)
    )

    @classmethod
    def from_itinerary(
        cls,
        itinerary: GeneratedItinerary,
        *,
        retry_count:       int = 0,
        llm_model:         Optional[str]   = None,
        latency_ms:        Optional[float] = None,
        prompt_tokens:     Optional[int]   = None,
        completion_tokens: Optional[int]   = None,
        prompt_version:    str = "itinerary_gen_v1",
    ) -> "ItineraryGenerationLog":
        """Build an ItineraryGenerationLog from a completed GeneratedItinerary."""
        return cls(
            itinerary_id=itinerary.itinerary_id,
            trip_id=itinerary.trip_id,
            overall_confidence=itinerary.overall_confidence,
            retry_count=retry_count,
            prompt_version=prompt_version,
            llm_model=llm_model,
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )
