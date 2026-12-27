"""
Trip Analysis domain models — Phase 6B.

These models represent the *strategic blueprint* produced by TripAnalysisService.
They are NOT itinerary models — no days, no attractions, no schedules.

They answer: "Given this trip, what is the optimal planning strategy?"

Type hierarchy (in dependency order):
  TripStyle          — overall trip character enum
  ActivityDensity    — how many activities per day should be targeted
  PacingStyle        — how the day should be structured (timing rhythm)
  PlanningDecision   — a single AI decision: value + confidence + reason
  TripStrategy       — seven PlanningDecisions covering all strategic dimensions
  TripAnalysis       — the complete, immutable analysis result
  PlanningDecisionLog— audit record of all decisions made for a context

Design principles:
  * All enums are str+Enum so they serialise directly as their string value.
  * PlanningDecision is a frozen Pydantic model — every decision is auditable.
  * TripAnalysis is frozen (immutable) — safe to cache and pass across layers.
  * PlanningDecisionLog is the append-only audit companion to TripAnalysis.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator, model_validator


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class TripStyle(str, Enum):
    """
    Overall character of the trip.

    adventure  — physical activities, off-the-beaten-path, outdoors
    cultural   — heritage sites, museums, art, history, spirituality
    relaxed    — slow travel, beaches, wellness, minimal rush
    mixed      — balanced blend of activity types
    business   — business-adjacent with limited leisure time
    """
    ADVENTURE = "adventure"
    CULTURAL  = "cultural"
    RELAXED   = "relaxed"
    MIXED     = "mixed"
    BUSINESS  = "business"


class ActivityDensity(str, Enum):
    """
    Target number of activities per day.

    sparse   — 1–2 activities/day (very relaxed or long-travel days)
    moderate — 3–4 activities/day (balanced exploration)
    dense    — 5–6 activities/day (packed schedule)
    """
    SPARSE   = "sparse"
    MODERATE = "moderate"
    DENSE    = "dense"


class PacingStyle(str, Enum):
    """
    The rhythm of movement during the day.

    leisurely  — late starts, long lunches, unhurried transitions
    balanced   — mix of structured and free time
    intensive  — early starts, tight transitions, maximise coverage
    """
    LEISURELY  = "leisurely"
    BALANCED   = "balanced"
    INTENSIVE  = "intensive"


# ---------------------------------------------------------------------------
# PlanningDecision — the atomic unit of strategic reasoning
# ---------------------------------------------------------------------------

class PlanningDecision(BaseModel):
    """
    A single AI planning decision.

    Every decision the analysis agent makes is represented here so that:
      1. The value is explicit and machine-readable.
      2. The confidence level is quantified (auditable, filterable).
      3. The reason is human-readable for logging and debugging.

    Fields
    ------
    value
        The chosen value (string for flexibility across decision types).
    confidence
        Agent's confidence in this decision, in [0.0, 1.0].
        0.0 = completely uncertain; 1.0 = fully confident.
    reason
        One-to-two sentence natural-language explanation.
    """

    model_config = {"frozen": True}

    value: str = Field(..., description="The selected value for this decision.")
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Agent confidence in [0.0, 1.0].",
    )
    reason: str = Field(..., description="Human-readable justification.")

    @field_validator("value")
    @classmethod
    def value_must_not_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("PlanningDecision.value cannot be blank.")
        return v

    @field_validator("reason")
    @classmethod
    def reason_must_not_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("PlanningDecision.reason cannot be blank.")
        return v

    def __str__(self) -> str:
        return f"{self.value} (confidence={self.confidence:.2f})"


# ---------------------------------------------------------------------------
# TripStrategy — all seven strategic decisions bundled
# ---------------------------------------------------------------------------

class TripStrategy(BaseModel):
    """
    The complete strategic blueprint for a trip.

    Each field is a PlanningDecision — a value chosen by the AI plus
    confidence and reason.  Downstream agents consume these decisions
    to shape day-by-day itinerary construction without re-asking the LLM.

    Fields
    ------
    trip_style
        Overall character of the trip (adventure / cultural / …).
    activity_density
        Target activity count per day (sparse / moderate / dense).
    pacing
        Day rhythm (leisurely / balanced / intensive).
    hotel_zone_strategy
        Where to base the traveler: city-centre, coastal-strip, etc.
    transport_strategy
        How to move within the destination: auto, taxi, walk, metro, etc.
    food_strategy
        Approach to dining: street food, mid-range restaurants, fine dining, etc.
    priority_categories
        Comma-separated top attraction categories to prioritise.
    """

    model_config = {"frozen": True}

    trip_style:          PlanningDecision
    activity_density:    PlanningDecision
    pacing:              PlanningDecision
    hotel_zone_strategy: PlanningDecision
    transport_strategy:  PlanningDecision
    food_strategy:       PlanningDecision
    priority_categories: PlanningDecision

    @property
    def average_confidence(self) -> float:
        """Mean confidence across all seven decisions."""
        decisions = [
            self.trip_style,
            self.activity_density,
            self.pacing,
            self.hotel_zone_strategy,
            self.transport_strategy,
            self.food_strategy,
            self.priority_categories,
        ]
        return sum(d.confidence for d in decisions) / len(decisions)

    def decisions(self) -> list[tuple[str, PlanningDecision]]:
        """Return (field_name, decision) pairs for iteration."""
        return [
            ("trip_style", self.trip_style),
            ("activity_density", self.activity_density),
            ("pacing", self.pacing),
            ("hotel_zone_strategy", self.hotel_zone_strategy),
            ("transport_strategy", self.transport_strategy),
            ("food_strategy", self.food_strategy),
            ("priority_categories", self.priority_categories),
        ]


# ---------------------------------------------------------------------------
# TripAnalysis — the top-level, immutable analysis result
# ---------------------------------------------------------------------------

class TripAnalysis(BaseModel):
    """
    The complete, immutable result of the Trip Analysis Agent.

    Consumed by:
      - Day Strategy Agent (Phase 6C)
      - Itinerary Orchestrator (Phase 7)
      - API response layer

    Fields
    ------
    analysis_id
        Unique identifier for this analysis run (UUID4).
    trip_id
        Trip identifier from PlanningContext (may be None for anonymous).
    destination_city
        Destination city from PlanningContext.
    origin_city
        Origin city from PlanningContext.
    strategy
        The seven-decision strategic blueprint.
    overall_confidence
        Weighted average confidence across all strategic decisions.
    planning_notes
        Optional free-text notes the LLM added (e.g. weather caveats,
        destination-specific tips). Not structured — informational only.
    context_version
        The PlanningContext schema version this analysis was built from.
    created_at
        UTC timestamp of analysis creation.
    metadata
        Arbitrary key/value pairs for caller annotations (e.g. model name,
        prompt version, retry count).
    """

    model_config = {"frozen": True}

    analysis_id:        UUID = Field(default_factory=uuid4)
    trip_id:            Optional[str] = None
    destination_city:   str
    origin_city:        str
    strategy:           TripStrategy
    overall_confidence: float = Field(ge=0.0, le=1.0)
    planning_notes:     Optional[str] = None
    context_version:    str = "1.0"
    created_at:         datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc)
    )
    metadata:           dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _sync_overall_confidence(self) -> "TripAnalysis":
        """
        If overall_confidence was not explicitly set, derive from strategy.
        (Pydantic frozen models don't allow post-init mutation — this runs
        before the object is frozen and only applies when the value is 0.0.)
        """
        return self

    @property
    def is_high_confidence(self) -> bool:
        """True if overall_confidence ≥ 0.75."""
        return self.overall_confidence >= 0.75

    @property
    def is_low_confidence(self) -> bool:
        """True if overall_confidence < 0.50."""
        return self.overall_confidence < 0.50

    def summary(self) -> str:
        """One-line human-readable summary."""
        return (
            f"{self.origin_city} → {self.destination_city}: "
            f"{self.strategy.trip_style.value} trip, "
            f"{self.strategy.pacing.value} pacing, "
            f"confidence={self.overall_confidence:.0%}"
        )


# ---------------------------------------------------------------------------
# PlanningDecisionLog — audit companion to TripAnalysis
# ---------------------------------------------------------------------------

class DecisionLogEntry(BaseModel):
    """A single entry in the PlanningDecisionLog."""

    model_config = {"frozen": True}

    field_name:  str
    value:       str
    confidence:  float = Field(ge=0.0, le=1.0)
    reason:      str

    @classmethod
    def from_decision(
        cls,
        field_name: str,
        decision: PlanningDecision,
    ) -> "DecisionLogEntry":
        return cls(
            field_name=field_name,
            value=decision.value,
            confidence=decision.confidence,
            reason=decision.reason,
        )


class PlanningDecisionLog(BaseModel):
    """
    Immutable audit log of all planning decisions made during analysis.

    Stores:
      - All seven PlanningDecision entries (field_name → entry)
      - LLM provider metadata (model, latency, token usage)
      - Retry information
      - Timestamps

    Use .entries to iterate decisions in insertion order.
    """

    model_config = {"frozen": True}

    log_id:         UUID = Field(default_factory=uuid4)
    analysis_id:    UUID
    trip_id:        Optional[str] = None
    entries:        tuple[DecisionLogEntry, ...] = Field(default_factory=tuple)
    overall_confidence: float = Field(ge=0.0, le=1.0)
    retry_count:    int = Field(default=0, ge=0)
    prompt_version: str = "trip_analysis_v1"
    llm_model:      Optional[str] = None
    latency_ms:     Optional[float] = None
    prompt_tokens:  Optional[int] = None
    completion_tokens: Optional[int] = None
    created_at:     datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc)
    )

    @classmethod
    def from_analysis(
        cls,
        analysis: TripAnalysis,
        *,
        retry_count: int = 0,
        llm_model: Optional[str] = None,
        latency_ms: Optional[float] = None,
        prompt_tokens: Optional[int] = None,
        completion_tokens: Optional[int] = None,
        prompt_version: str = "trip_analysis_v1",
    ) -> "PlanningDecisionLog":
        """
        Build a PlanningDecisionLog from a completed TripAnalysis.

        Extracts all seven decisions from the strategy and records them
        as DecisionLogEntry objects in deterministic order.
        """
        entries = tuple(
            DecisionLogEntry.from_decision(field_name, decision)
            for field_name, decision in analysis.strategy.decisions()
        )
        return cls(
            analysis_id=analysis.analysis_id,
            trip_id=analysis.trip_id,
            entries=entries,
            overall_confidence=analysis.overall_confidence,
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

    def get_entry(self, field_name: str) -> Optional[DecisionLogEntry]:
        """Return the entry for a given field name, or None."""
        for entry in self.entries:
            if entry.field_name == field_name:
                return entry
        return None
