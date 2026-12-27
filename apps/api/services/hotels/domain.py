"""
Hotel Recommendation domain models — Phase 7B.

Pure Pydantic models — not ORM models. Hotels are discovery-driven,
city-scoped, and scored deterministically against user preferences.

Entities:
  HotelStyle            — enum of accommodation tiers
  HotelAmenity          — enum of hotel amenities
  HotelCandidate        — raw, un-scored hotel from the repository
  RankedHotel           — HotelCandidate with computed score metadata
  HotelDiscoveryResult  — service output: ranked hotels + metadata

Design notes:
  - All models are frozen (model_config = {"frozen": True}).
  - score is always in [0.0, 1.0].
  - average_price_per_night is float (INR).
  - popularity_score is normalised [0.0, 1.0] before this layer.
  - amenities stored as frozenset for O(1) membership tests.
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

class HotelStyle(str, Enum):
    """
    Accommodation tier / style.

    Maps to the user's accommodation_style preference and to BudgetCategory
    strategy names (backpacker → HOSTEL/BUDGET, mid_range → MID_RANGE, etc.)

    hostel    — dormitory-style; lowest cost; social atmosphere
    budget    — private room; basic amenities; value-focused
    mid_range — comfortable; good amenities; most popular tier
    boutique  — characterful; design-led; premium experience
    luxury    — 5-star; full service; high-end amenities
    """
    HOSTEL    = "hostel"
    BUDGET    = "budget"
    MID_RANGE = "mid_range"
    BOUTIQUE  = "boutique"
    LUXURY    = "luxury"


class HotelAmenity(str, Enum):
    """
    Standard hotel amenities for filtering and scoring.
    """
    WIFI             = "wifi"
    PARKING          = "parking"
    POOL             = "pool"
    GYM              = "gym"
    SPA              = "spa"
    RESTAURANT       = "restaurant"
    BREAKFAST        = "breakfast"
    BAR              = "bar"
    ROOM_SERVICE     = "room_service"
    AC               = "ac"
    AIRPORT_SHUTTLE  = "airport_shuttle"
    CONCIERGE        = "concierge"
    LAUNDRY          = "laundry"
    PET_FRIENDLY     = "pet_friendly"
    ROOFTOP          = "rooftop"


# Style adjacency for scoring: distance 0 = exact, 1 = adjacent, 2+ = far
_STYLE_ORDER: list[HotelStyle] = [
    HotelStyle.HOSTEL,
    HotelStyle.BUDGET,
    HotelStyle.MID_RANGE,
    HotelStyle.BOUTIQUE,
    HotelStyle.LUXURY,
]


def style_distance(a: HotelStyle, b: HotelStyle) -> int:
    """Return the ordinal distance between two HotelStyle values (0 = exact)."""
    try:
        return abs(_STYLE_ORDER.index(a) - _STYLE_ORDER.index(b))
    except ValueError:
        return 2


# ---------------------------------------------------------------------------
# HotelCandidate — raw, un-scored hotel from the repository
# ---------------------------------------------------------------------------

class HotelCandidate(BaseModel):
    """
    A raw, un-scored hotel from HotelRepository.

    HotelCandidate is the repository's wire format — it carries all
    data needed for scoring but has no computed fields.

    After scoring, candidates are promoted to RankedHotel objects.

    Fields
    ------
    hotel_id
        Unique identifier (auto-generated UUID4 if not provided).
    name
        Display name of the hotel.
    city
        Destination city (display-case; lookup is case-insensitive).
    zone
        Neighbourhood or area within the city (e.g. "Old City", "Banjara Hills").
    style
        Accommodation tier (HotelStyle enum).
    rating
        Guest rating 0.0–5.0. None = unrated.
    review_count
        Number of guest reviews. 0 = unreviewed.
    popularity_score
        Provider-normalised [0.0, 1.0] popularity signal.
    average_price_per_night
        Per-room, per-night price in INR.
    amenities
        frozenset of HotelAmenity values.
    is_recommended
        True if the hotel is an editorial pick / staff favourite.
    description
        Short display description.
    """

    model_config = {"frozen": True}

    hotel_id:                UUID            = Field(default_factory=uuid4)
    name:                    str             = Field(..., min_length=1)
    city:                    str             = Field(..., min_length=1)
    zone:                    str             = ""
    style:                   HotelStyle
    rating:                  Optional[float] = Field(default=None, ge=0.0, le=5.0)
    review_count:            int             = Field(default=0, ge=0)
    popularity_score:        float           = Field(default=0.0, ge=0.0, le=1.0)
    average_price_per_night: float           = Field(default=0.0, ge=0.0)
    amenities:               frozenset[HotelAmenity] = Field(default_factory=frozenset)
    is_recommended:          bool            = False
    description:             str             = ""

    @field_validator("name", "city")
    @classmethod
    def strip_non_empty(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Field cannot be blank.")
        return stripped

    @field_validator("amenities", mode="before")
    @classmethod
    def coerce_amenities(cls, v: Any) -> frozenset:
        """Accept list, set, frozenset, or None; normalise to frozenset."""
        if v is None:
            return frozenset()
        if isinstance(v, (list, set, frozenset, tuple)):
            return frozenset(
                HotelAmenity(a) if isinstance(a, str) else a
                for a in v
            )
        return frozenset()

    @property
    def is_free(self) -> bool:
        """True if average_price_per_night is zero (e.g. hostel dorm free promos)."""
        return self.average_price_per_night == 0.0

    @property
    def style_label(self) -> str:
        """Human-readable style label."""
        return self.style.value.replace("_", " ").title()

    @property
    def has_amenity(self) -> "HotelAmenityChecker":
        """Fluent amenity checker: hotel.has_amenity[HotelAmenity.POOL]."""
        return HotelAmenityChecker(self.amenities)

    def summary(self) -> str:
        """One-line human-readable hotel summary."""
        rating_str = f"{self.rating:.1f}/5" if self.rating else "unrated"
        return (
            f"{self.name} [{self.style_label}] — {rating_str}, "
            f"{self.review_count} reviews, ₹{self.average_price_per_night:.0f}/night"
        )


class HotelAmenityChecker:
    """Helper for amenity membership tests via [] syntax."""

    __slots__ = ("_amenities",)

    def __init__(self, amenities: frozenset[HotelAmenity]) -> None:
        self._amenities = amenities

    def __getitem__(self, amenity: HotelAmenity) -> bool:
        return amenity in self._amenities


# ---------------------------------------------------------------------------
# RankedHotel — HotelCandidate with computed score metadata
# ---------------------------------------------------------------------------

class RankedHotel(BaseModel):
    """
    A HotelCandidate with a deterministic composite score and breakdown.

    Produced by HotelDiscoveryService.discover() and consumed by:
      - PlanningContext (as hotel recommendation payload)
      - API response layer

    Fields
    ------
    hotel
        The underlying HotelCandidate domain object.
    score
        Composite score in [0.0, 1.0]. Higher = better match.
    score_breakdown
        Per-dimension weighted contributions (for transparency/debugging).
    reason
        Human-readable explanation for why this hotel was ranked here.
    is_fallback
        True if returned via relaxed style/budget filter.
    rank
        1-indexed position in the sorted result list (1 = best match).
    """

    model_config = {"frozen": True}

    hotel:           HotelCandidate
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
        """True if this is among the top 3 ranked hotels."""
        return self.rank <= 3

    @property
    def price_per_night(self) -> float:
        """Convenience accessor for hotel price."""
        return self.hotel.average_price_per_night

    def summary(self) -> str:
        """One-line summary with rank, score, and price."""
        return (
            f"#{self.rank} {self.hotel.name} [{self.hotel.style_label}] "
            f"score={self.score:.4f} ₹{self.hotel.average_price_per_night:.0f}/night"
        )


# ---------------------------------------------------------------------------
# HotelDiscoveryResult — service output
# ---------------------------------------------------------------------------

class HotelDiscoveryResult(BaseModel):
    """
    Output from HotelDiscoveryService.discover().

    Mirrors the shape of DiscoveryResult / TransportRecommendation
    for consistency across the recommendation layer.

    Fields
    ------
    result_id
        Unique identifier for this discovery run (UUID4).
    city
        Destination city for which hotels were discovered.
    budget_per_night
        Budget constraint used for scoring (INR per night).
    accommodation_style
        Preferred hotel style supplied to the service.
    ranked_hotels
        Ordered tuple of RankedHotel (descending by score).
    total_candidates
        Number of candidates retrieved before any ranking.
    fallback_note
        Human-readable note if style/budget filters were relaxed.
    created_at
        UTC timestamp of discovery run.
    metadata
        Arbitrary key/value pairs (weights, top_n, duration_ms, etc.).
    """

    model_config = {"frozen": True}

    result_id:           UUID            = Field(default_factory=uuid4)
    city:                str
    budget_per_night:    Optional[float] = None
    accommodation_style: Optional[HotelStyle] = None
    ranked_hotels:       tuple[RankedHotel, ...] = Field(default_factory=tuple)
    total_candidates:    int = Field(default=0, ge=0)
    fallback_note:       Optional[str] = None
    created_at:          datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc)
    )
    metadata:            dict[str, Any] = Field(default_factory=dict)

    @property
    def top_hotel(self) -> Optional[RankedHotel]:
        """Highest-ranked hotel, or None if result is empty."""
        return self.ranked_hotels[0] if self.ranked_hotels else None

    @property
    def is_empty(self) -> bool:
        """True if no hotels were discovered."""
        return len(self.ranked_hotels) == 0

    @property
    def recommended_hotels(self) -> tuple[RankedHotel, ...]:
        """Subset of ranked hotels that are editorial picks."""
        return tuple(h for h in self.ranked_hotels if h.hotel.is_recommended)

    def get_by_style(self, style: HotelStyle) -> tuple[RankedHotel, ...]:
        """Return ranked hotels filtered by style, preserving order."""
        return tuple(h for h in self.ranked_hotels if h.hotel.style == style)

    def within_budget(self, budget: float) -> tuple[RankedHotel, ...]:
        """Return ranked hotels at or below the given nightly budget."""
        return tuple(h for h in self.ranked_hotels if h.hotel.average_price_per_night <= budget)

    def summary(self) -> str:
        """One-line human-readable discovery result summary."""
        top_name = self.top_hotel.hotel.name if self.top_hotel else "—"
        budget_str = (
            f"₹{self.budget_per_night:.0f}/night budget, "
            if self.budget_per_night else ""
        )
        return (
            f"{self.city}: {len(self.ranked_hotels)} hotels ranked "
            f"({budget_str}top: {top_name})"
        )
