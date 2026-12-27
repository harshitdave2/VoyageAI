"""
Attraction Discovery domain models — Phase 7A.

These are pure Pydantic models — not ORM models. Attractions are
discovery-driven (preference-specific, city-scoped) and exist
independently of the database Attraction ORM model.

Entities:
  AttractionCategory — canonical category enum (str + Enum)
  TripStyle          — enum for trip style influencing scoring
  TravelPace         — enum for pacing affecting filtering
  Attraction         — immutable representation of a discovered attraction
  AttractionCandidate — a raw, un-scored attraction from the repository
  ScoredAttraction   — Attraction with computed score metadata
  DiscoveryResult    — service output: ranked attractions + metadata

Design notes:
  - All models are frozen (model_config = {"frozen": True}) — downstream
    agents cannot mutate them.
  - score is always in [0.0, 1.0].
  - review_count and rating are always present (nullable with defaults).
  - popularity is a normalised 0–1 signal, provider-computed before reaching
    this layer.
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

class AttractionCategory(str, Enum):
    """
    Canonical attraction categories.

    Used for category-match scoring and category-based interest inference.
    Values match the category field in the Attraction ORM model.
    """
    HERITAGE     = "heritage"
    NATURE       = "nature"
    ADVENTURE    = "adventure"
    PHOTOGRAPHY  = "photography"
    RELIGIOUS    = "religious"
    MUSEUM       = "museum"
    SHOPPING     = "shopping"
    NIGHTLIFE    = "nightlife"
    BEACH        = "beach"
    HILL_STATION = "hill_station"
    WATERFALL    = "waterfall"
    FOOD         = "food"
    OTHER        = "other"


class TripStyle(str, Enum):
    """
    Overall trip style that influences attraction scoring.

    cultural    — heritage, museums, local experiences
    adventure   — outdoor, trekking, sports
    relaxation  — beaches, wellness, slow pace
    photography — scenic spots, viewpoints, golden hours
    pilgrimage  — religious sites, spiritual experiences
    mixed       — balanced across all categories
    """
    CULTURAL    = "cultural"
    ADVENTURE   = "adventure"
    RELAXATION  = "relaxation"
    PHOTOGRAPHY = "photography"
    PILGRIMAGE  = "pilgrimage"
    MIXED       = "mixed"


class TravelPace(str, Enum):
    """
    Travel pace affecting how many attractions fit in a day.

    slow    — 1–2 attractions per day; leisurely
    moderate — 3–4 attractions per day; balanced
    fast    — 5+ attractions per day; packed schedule
    """
    SLOW     = "slow"
    MODERATE = "moderate"
    FAST     = "fast"


# ---------------------------------------------------------------------------
# Attraction — immutable representation of a discovered attraction
# ---------------------------------------------------------------------------

class Attraction(BaseModel):
    """
    Immutable representation of an attraction in the discovery subsystem.

    This is the primary domain entity produced by AttractionRepository
    and consumed by AttractionDiscoveryService.

    Distinct from the SQLAlchemy Attraction ORM model — this is a pure
    value object with no database dependencies.

    Fields
    ------
    attraction_id
        Unique identifier. Auto-generated UUID4 if not provided.
    name
        Display name of the attraction.
    city
        Destination city (normalised, lowercase).
    category
        Primary category (AttractionCategory enum).
    tags
        Descriptive tags for interest-matching (e.g. ["scenic", "heritage"]).
    rating
        Quality score on 0.0–5.0 scale. None = unrated.
    review_count
        Number of reviews. 0 = unreviewed.
    popularity
        Provider-normalised popularity signal [0.0, 1.0]. Higher = more visited.
    entry_fee
        Per-person entry fee in INR. 0.0 = free entry.
    avg_duration_hours
        Typical visit duration in hours.
    photography_score
        Photography value 1–10 (None = unknown).
    best_time_of_day
        "morning" | "afternoon" | "evening" | "night" | None.
    is_must_see
        True if the attraction is considered a top highlight.
    description
        Short description for display.
    """

    model_config = {"frozen": True}

    attraction_id:      UUID          = Field(default_factory=uuid4)
    name:               str           = Field(..., min_length=1)
    city:               str           = Field(..., min_length=1)
    category:           AttractionCategory
    tags:               tuple[str, ...] = Field(default_factory=tuple)
    rating:             Optional[float] = Field(default=None, ge=0.0, le=5.0)
    review_count:       int           = Field(default=0, ge=0)
    popularity:         float         = Field(default=0.0, ge=0.0, le=1.0)
    entry_fee:          float         = Field(default=0.0, ge=0.0)
    avg_duration_hours: float         = Field(default=2.0, ge=0.0)
    photography_score:  Optional[int] = Field(default=None, ge=1, le=10)
    best_time_of_day:   Optional[str] = None
    is_must_see:        bool          = False
    description:        str           = ""

    @field_validator("name", "city")
    @classmethod
    def strip_and_non_empty(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Field cannot be blank.")
        return stripped

    @field_validator("tags", mode="before")
    @classmethod
    def normalise_tags(cls, v: Any) -> tuple[str, ...]:
        """Accept list or tuple of tags; normalise to lowercase stripped tuple."""
        if v is None:
            return ()
        return tuple(t.lower().strip() for t in v if t and t.strip())

    @field_validator("best_time_of_day")
    @classmethod
    def validate_best_time(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        allowed = {"morning", "afternoon", "evening", "night"}
        if v.lower() not in allowed:
            raise ValueError(
                f"best_time_of_day must be one of {allowed}, got {v!r}"
            )
        return v.lower()

    @property
    def is_free(self) -> bool:
        """True if entry is free."""
        return self.entry_fee == 0.0

    @property
    def category_label(self) -> str:
        """Human-readable category label."""
        return self.category.value.replace("_", " ").title()

    def summary(self) -> str:
        """One-line human-readable attraction summary."""
        fee_str = "Free" if self.is_free else f"₹{self.entry_fee:.0f}"
        rating_str = f"{self.rating:.1f}/5" if self.rating else "unrated"
        return (
            f"{self.name} [{self.category_label}] "
            f"— {rating_str}, {self.review_count} reviews, {fee_str} entry"
        )


# ---------------------------------------------------------------------------
# AttractionCandidate — raw, un-scored attraction from repository
# ---------------------------------------------------------------------------

class AttractionCandidate(BaseModel):
    """
    A raw, un-scored attraction from the AttractionRepository.

    AttractionCandidate is the input to the scoring pipeline. It carries
    the same fields as Attraction but without the UUID and computed
    properties — it is the repository's wire format before promotion
    to a full Attraction domain object.

    Used by:
      - InMemoryAttractionRepository to return raw data
      - AttractionDiscoveryService.discover() to build Attraction objects

    After scoring, candidates are promoted to ScoredAttraction objects.
    """

    model_config = {"frozen": True}

    name:               str
    city:               str
    category:           AttractionCategory
    tags:               tuple[str, ...] = Field(default_factory=tuple)
    rating:             Optional[float] = Field(default=None, ge=0.0, le=5.0)
    review_count:       int           = Field(default=0, ge=0)
    popularity:         float         = Field(default=0.0, ge=0.0, le=1.0)
    entry_fee:          float         = Field(default=0.0, ge=0.0)
    avg_duration_hours: float         = Field(default=2.0, ge=0.0)
    photography_score:  Optional[int] = Field(default=None, ge=1, le=10)
    best_time_of_day:   Optional[str] = None
    is_must_see:        bool          = False
    description:        str           = ""

    @field_validator("tags", mode="before")
    @classmethod
    def normalise_tags(cls, v: Any) -> tuple[str, ...]:
        if v is None:
            return ()
        return tuple(t.lower().strip() for t in v if t and t.strip())

    def to_attraction(self) -> Attraction:
        """Promote this candidate to a full Attraction domain object."""
        return Attraction(
            name=self.name,
            city=self.city,
            category=self.category,
            tags=self.tags,
            rating=self.rating,
            review_count=self.review_count,
            popularity=self.popularity,
            entry_fee=self.entry_fee,
            avg_duration_hours=self.avg_duration_hours,
            photography_score=self.photography_score,
            best_time_of_day=self.best_time_of_day,
            is_must_see=self.is_must_see,
            description=self.description,
        )


# ---------------------------------------------------------------------------
# ScoredAttraction — Attraction with computed score metadata
# ---------------------------------------------------------------------------

class ScoredAttraction(BaseModel):
    """
    An Attraction with a computed composite score and score breakdown.

    Produced by AttractionDiscoveryService.rank() and consumed by:
      - Itinerary builder (downstream)
      - API response layer

    Fields
    ------
    attraction
        The scored Attraction domain object.
    score
        Composite score in [0.0, 1.0]. Higher = better match.
    score_breakdown
        Per-dimension weighted contributions (for transparency/debugging).
    reason
        Human-readable explanation for why this attraction was ranked here.
    is_fallback
        True if this was returned via relaxed filter criteria.
    rank
        1-indexed rank in the sorted result list (1 = best).
    """

    model_config = {"frozen": True}

    attraction:      Attraction
    score:           float = Field(..., ge=0.0, le=1.0)
    score_breakdown: dict[str, float] = Field(default_factory=dict)
    reason:          str  = ""
    is_fallback:     bool = False
    rank:            int  = Field(default=1, ge=1)

    @field_validator("score")
    @classmethod
    def clamp_score(cls, v: float) -> float:
        return max(0.0, min(1.0, round(v, 4)))

    @property
    def is_top_pick(self) -> bool:
        """True if this is among the top 3 ranked attractions."""
        return self.rank <= 3

    def summary(self) -> str:
        """One-line summary with rank and score."""
        return f"#{self.rank} {self.attraction.summary()} [score={self.score:.3f}]"


# ---------------------------------------------------------------------------
# DiscoveryResult — service output
# ---------------------------------------------------------------------------

class DiscoveryResult(BaseModel):
    """
    Output from AttractionDiscoveryService.discover().

    Mirrors the shape of TransportRecommendation / BudgetRecommendation
    for consistency with the recommendation layer.

    Fields
    ------
    result_id
        Unique identifier for this discovery run (UUID4).
    city
        Destination city for which attractions were discovered.
    interests
        User interests used for scoring.
    trip_style
        Trip style applied during scoring.
    pace
        Travel pace used for filtering.
    ranked_attractions
        Ordered list of ScoredAttraction (descending by score).
    total_candidates
        Number of candidates retrieved before filtering and ranking.
    filtered_count
        Number of candidates that passed all filters.
    fallback_note
        Human-readable note if fallback criteria were applied.
    created_at
        UTC timestamp of discovery run.
    metadata
        Arbitrary key/value pairs (scoring weights, filter params, etc.).
    """

    model_config = {"frozen": True}

    result_id:           UUID     = Field(default_factory=uuid4)
    city:                str
    interests:           tuple[str, ...] = Field(default_factory=tuple)
    trip_style:          Optional[TripStyle] = None
    pace:                Optional[TravelPace] = None
    ranked_attractions:  tuple[ScoredAttraction, ...] = Field(default_factory=tuple)
    total_candidates:    int = Field(default=0, ge=0)
    filtered_count:      int = Field(default=0, ge=0)
    fallback_note:       Optional[str] = None
    created_at:          datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc)
    )
    metadata:            dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_counts(self) -> "DiscoveryResult":
        if self.filtered_count > self.total_candidates:
            raise ValueError(
                f"filtered_count ({self.filtered_count}) cannot exceed "
                f"total_candidates ({self.total_candidates})."
            )
        return self

    @property
    def top_attraction(self) -> Optional[ScoredAttraction]:
        """The highest-ranked attraction, or None if result is empty."""
        return self.ranked_attractions[0] if self.ranked_attractions else None

    @property
    def is_empty(self) -> bool:
        """True if no attractions were discovered."""
        return len(self.ranked_attractions) == 0

    @property
    def must_see_attractions(self) -> tuple[ScoredAttraction, ...]:
        """Subset of ranked attractions that are must-see."""
        return tuple(
            s for s in self.ranked_attractions
            if s.attraction.is_must_see
        )

    def get_by_category(
        self, category: AttractionCategory
    ) -> tuple[ScoredAttraction, ...]:
        """Return ranked attractions filtered by category, preserving order."""
        return tuple(
            s for s in self.ranked_attractions
            if s.attraction.category == category
        )

    def summary(self) -> str:
        """One-line human-readable discovery result summary."""
        top_name = self.top_attraction.attraction.name if self.top_attraction else "—"
        return (
            f"{self.city}: {len(self.ranked_attractions)} attractions ranked "
            f"(of {self.total_candidates} candidates), top: {top_name}"
        )
