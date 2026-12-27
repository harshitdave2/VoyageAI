"""
Day Strategy domain models — Phase 6C.

These models represent the *per-day strategic blueprint* produced by
DayStrategyService. They are NOT itinerary models — no attraction names,
no time slots, no route sequences.

They answer: "For each day of this trip, what is the optimal structure?"

Type hierarchy (in dependency order):
  DayTheme         — the character/purpose of a single day
  DayIntensity     — how packed the day should be
  DayStrategy      — the complete plan for one day
  TripDayPlan      — all days bundled (immutable)
  DayStrategyLogEntry — one audit entry per day
  DayStrategyLog   — the full audit companion for a TripDayPlan run

Budget design:
  * DayStrategy.budget_weight is the LLM-provided relative weight ∈ [0.0, 2.0].
    1.0 = average-intensity day. 0.5 = lighter. 1.5 = heavier.
  * DayStrategy.budget_target_amount is computed by DayStrategyService,
    deterministically, from BudgetAllocation.amount(ACTIVITIES) and the
    normalised weights. No arithmetic is delegated to the LLM.
  * Display-friendly formatting is the responsibility of the API/schema layer.

Design principles:
  * All enums are str+Enum — they serialise as their string value.
  * DayStrategy is frozen — downstream agents cannot mutate it.
  * TripDayPlan.days is a tuple ordered by day_number (1-indexed, contiguous).
  * DayStrategyLog is the immutable audit trail for compliance and debugging.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class DayTheme(str, Enum):
    """
    The character or primary purpose of a single travel day.

    arrival     — check-in day / orientation; lighter schedule
    exploration — broad coverage of the destination; varied activities
    deep_dive   — focused deep exploration of one zone or theme
    relaxation  — slow, wellness, beach, free time, recovery
    departure   — checkout + travel home; activities end early
    transit     — inter-city or inter-country travel day
    """
    ARRIVAL     = "arrival"
    EXPLORATION = "exploration"
    DEEP_DIVE   = "deep_dive"
    RELAXATION  = "relaxation"
    DEPARTURE   = "departure"
    TRANSIT     = "transit"


class DayIntensity(str, Enum):
    """
    How packed the day's schedule should be.

    light    — 1–2 activities; leisurely, flexible, no rushing
    moderate — 3–4 activities; one rest period; balanced
    full     — 5–6 activities; minimal breaks; early start
    """
    LIGHT    = "light"
    MODERATE = "moderate"
    FULL     = "full"


# ---------------------------------------------------------------------------
# DayStrategy — the plan for a single day
# ---------------------------------------------------------------------------

class DayStrategy(BaseModel):
    """
    The complete strategic plan for one travel day.

    Produced by DayStrategyService and consumed by downstream itinerary
    agents to select and schedule attractions.

    Budget fields
    -------------
    budget_weight
        Relative spending weight for this day, provided by the LLM.
        Range [0.0, 2.0]. A value of 1.0 represents an average-intensity
        day. Arrival / departure days are typically 0.3–0.6; heavy
        exploration days are 1.2–1.8.
        The LLM provides strategic intent; actual arithmetic stays in the
        service layer.
    budget_target_amount
        Activities budget allocation for this day, in INR.
        Computed deterministically by DayStrategyService from
        BudgetAllocation.amount(ACTIVITIES) and the normalised weights.
        NEVER produced by the LLM.

    Fields
    ------
    day_number
        1-indexed position in the trip. Day 1 = first travel day.
    theme
        Primary character of this day (arrival, exploration, etc.).
    intensity
        Packing level: light / moderate / full.
    focus_categories
        Attraction categories to prioritise (e.g. ["heritage", "food"]).
    budget_weight
        LLM-provided relative spending weight ∈ [0.0, 2.0].
    budget_target_amount
        Service-computed daily activities budget in INR (Decimal).
    confidence
        Agent confidence ∈ [0.0, 1.0].
    reason
        One-to-two sentence justification for theme and intensity choices.
    """

    model_config = {"frozen": True}

    day_number:           int     = Field(..., ge=1, description="1-indexed day position.")
    theme:                DayTheme
    intensity:            DayIntensity
    focus_categories:     list[str] = Field(..., min_length=1)
    budget_weight:        float   = Field(
        ..., ge=0.0, le=2.0,
        description="LLM-provided relative day weight [0.0, 2.0]. 1.0 = average day.",
    )
    budget_target_amount: Decimal = Field(
        ..., ge=Decimal("0"),
        description="Service-computed daily activities budget in INR.",
    )
    confidence:           float   = Field(..., ge=0.0, le=1.0)
    reason:               str     = Field(..., description="Justification for this day's structure.")

    @field_validator("focus_categories")
    @classmethod
    def focus_categories_must_not_be_empty(cls, v: list[str]) -> list[str]:
        stripped = [c.strip() for c in v if c.strip()]
        if not stripped:
            raise ValueError("focus_categories must contain at least one non-blank category.")
        return stripped

    @field_validator("reason")
    @classmethod
    def reason_must_not_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("reason cannot be blank.")
        return v

    @property
    def is_light_day(self) -> bool:
        """True if intensity is LIGHT (arrival / departure style)."""
        return self.intensity == DayIntensity.LIGHT

    @property
    def is_arrival_or_departure(self) -> bool:
        """True if the day is arrival or departure themed."""
        return self.theme in (DayTheme.ARRIVAL, DayTheme.DEPARTURE)

    @property
    def budget_target_display(self) -> str:
        """Human-readable budget target string. Backend-generated, never LLM-generated."""
        return f"₹{self.budget_target_amount:.0f}"

    def summary(self) -> str:
        """One-line human-readable day summary."""
        cats = ", ".join(self.focus_categories[:3])
        return (
            f"Day {self.day_number}: {self.theme.value} / {self.intensity.value} "
            f"[{cats}] @ {self.budget_target_display} "
            f"(weight={self.budget_weight:.2f}, conf={self.confidence:.0%})"
        )


# ---------------------------------------------------------------------------
# TripDayPlan — the complete multi-day strategy result
# ---------------------------------------------------------------------------

class TripDayPlan(BaseModel):
    """
    The complete, immutable multi-day strategy for a trip.

    Produced by DayStrategyService and consumed by:
      - Itinerary Orchestrator (Phase 7)
      - API response layer

    Fields
    ------
    plan_id
        Unique identifier for this planning run (UUID4).
    trip_id
        Trip identifier (may be None for anonymous planning).
    destination_city
        Destination from the analysis context.
    num_days
        Total number of travel days (= len(days)).
    days
        Ordered tuple of DayStrategy, one per day (1-indexed, contiguous).
    total_activities_budget
        Total activities budget in INR used for weight-based allocation.
        Copied from BudgetAllocation at plan construction time.
    overall_confidence
        Weighted mean confidence across all days.
    planning_notes
        Optional free-text LLM notes (destination tips, weather caveats).
    created_at
        UTC timestamp of plan creation.
    metadata
        Arbitrary key/value pairs (e.g. prompt_version, model name).
    """

    model_config = {"frozen": True}

    plan_id:                UUID     = Field(default_factory=uuid4)
    trip_id:                Optional[str] = None
    destination_city:       str
    num_days:               int      = Field(..., ge=0)
    days:                   tuple[DayStrategy, ...] = Field(default_factory=tuple)
    total_activities_budget: Decimal = Field(
        default=Decimal("0"),
        ge=Decimal("0"),
        description="Total activities budget used for weight normalisation (INR).",
    )
    overall_confidence:     float    = Field(..., ge=0.0, le=1.0)
    planning_notes:         Optional[str] = None
    created_at:             datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc)
    )
    metadata:               dict[str, Any] = Field(default_factory=dict)

    @field_validator("days")
    @classmethod
    def days_must_be_ordered(cls, v: tuple[DayStrategy, ...]) -> tuple[DayStrategy, ...]:
        """Days must be in ascending day_number order."""
        nums = [d.day_number for d in v]
        if nums != sorted(nums):
            raise ValueError(
                f"TripDayPlan.days must be ordered by day_number. Got: {nums}"
            )
        return v

    @property
    def average_confidence(self) -> float:
        """Mean confidence across all day strategies."""
        if not self.days:
            return 0.0
        return sum(d.confidence for d in self.days) / len(self.days)

    @property
    def is_complete(self) -> bool:
        """True if the plan has exactly num_days strategies."""
        return len(self.days) == self.num_days

    @property
    def total_allocated_budget(self) -> Decimal:
        """Sum of all day budget_target_amounts (cross-check against activities budget)."""
        return sum((d.budget_target_amount for d in self.days), Decimal("0"))

    def get_day(self, day_number: int) -> Optional[DayStrategy]:
        """Return the DayStrategy for a given 1-indexed day, or None."""
        for d in self.days:
            if d.day_number == day_number:
                return d
        return None

    @property
    def arrival_day(self) -> Optional[DayStrategy]:
        """Return day 1 (arrival day) if present."""
        return self.get_day(1)

    @property
    def departure_day(self) -> Optional[DayStrategy]:
        """Return the last day (departure day) if present."""
        return self.get_day(self.num_days)

    def summary(self) -> str:
        """One-line human-readable plan summary."""
        return (
            f"{self.destination_city}: {self.num_days}-day plan, "
            f"activities budget ₹{self.total_activities_budget:.0f}, "
            f"confidence={self.overall_confidence:.0%}"
        )


# ---------------------------------------------------------------------------
# DayStrategyLogEntry — one audit entry per day
# ---------------------------------------------------------------------------

class DayStrategyLogEntry(BaseModel):
    """A single entry in the DayStrategyLog, one per day."""

    model_config = {"frozen": True}

    day_number:           int
    theme:                str
    intensity:            str
    budget_weight:        float   = Field(..., ge=0.0, le=2.0)
    budget_target_amount: Decimal = Field(..., ge=Decimal("0"))
    confidence:           float   = Field(..., ge=0.0, le=1.0)
    reason:               str

    @classmethod
    def from_strategy(cls, strategy: DayStrategy) -> "DayStrategyLogEntry":
        """Build a log entry from a DayStrategy."""
        return cls(
            day_number=strategy.day_number,
            theme=strategy.theme.value,
            intensity=strategy.intensity.value,
            budget_weight=strategy.budget_weight,
            budget_target_amount=strategy.budget_target_amount,
            confidence=strategy.confidence,
            reason=strategy.reason,
        )


# ---------------------------------------------------------------------------
# DayStrategyLog — the full audit companion for a TripDayPlan run
# ---------------------------------------------------------------------------

class DayStrategyLog(BaseModel):
    """
    Immutable audit log for a DayStrategyService run.

    Stores:
      - One DayStrategyLogEntry per day (ordered by day_number)
      - LLM provider metadata (model, latency, token usage)
      - Retry information
      - Timestamps

    Use .entries to iterate day entries in order.
    """

    model_config = {"frozen": True}

    log_id:             UUID     = Field(default_factory=uuid4)
    plan_id:            UUID
    trip_id:            Optional[str] = None
    entries:            tuple[DayStrategyLogEntry, ...] = Field(default_factory=tuple)
    overall_confidence: float    = Field(..., ge=0.0, le=1.0)
    retry_count:        int      = Field(default=0, ge=0)
    prompt_version:     str      = "day_strategy_v1"
    llm_model:          Optional[str]   = None
    latency_ms:         Optional[float] = None
    prompt_tokens:      Optional[int]   = None
    completion_tokens:  Optional[int]   = None
    created_at:         datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc)
    )

    @classmethod
    def from_plan(
        cls,
        plan: TripDayPlan,
        *,
        retry_count: int = 0,
        llm_model: Optional[str] = None,
        latency_ms: Optional[float] = None,
        prompt_tokens: Optional[int] = None,
        completion_tokens: Optional[int] = None,
        prompt_version: str = "day_strategy_v1",
    ) -> "DayStrategyLog":
        """Build a DayStrategyLog from a completed TripDayPlan."""
        entries = tuple(
            DayStrategyLogEntry.from_strategy(ds) for ds in plan.days
        )
        return cls(
            plan_id=plan.plan_id,
            trip_id=plan.trip_id,
            entries=entries,
            overall_confidence=plan.overall_confidence,
            retry_count=retry_count,
            prompt_version=prompt_version,
            llm_model=llm_model,
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )

    @property
    def entry_count(self) -> int:
        return len(self.entries)

    @property
    def average_confidence(self) -> float:
        if not self.entries:
            return 0.0
        return sum(e.confidence for e in self.entries) / len(self.entries)

    def get_entry(self, day_number: int) -> Optional[DayStrategyLogEntry]:
        """Return the log entry for a given day number, or None."""
        for entry in self.entries:
            if entry.day_number == day_number:
                return entry
        return None
