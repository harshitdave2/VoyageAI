"""
Transport domain dataclasses.

These are pure Python objects — not ORM models. Transport routes are
provider-driven (dynamic, date-specific) so they don't live in PostgreSQL.

Entities:
  ArrivalWindow    — user's acceptable arrival time range
  DepartureWindow  — user's acceptable departure time range
  TransportLeg     — a single segment of a journey (one vehicle/operator)
  TransportRoute   — complete journey (1..N legs); single-leg = direct
  TransportRecommendation — service output wrapper (mirrors RecommendationResult)

Design notes:
  - all monetary values in INR (Decimal for precision)
  - times are naive datetime.time objects (UTC+5:30 assumed for Indian routes)
  - comfort_score is provider-normalized to [0.0, 1.0] before reaching this layer
  - availability mirrors TransportAvailability enum values: available/limited/waitlist/unknown
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import time
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from services.transport.scorer import ScoredRoute


# ---------------------------------------------------------------------------
# Time windows (search preferences)
# ---------------------------------------------------------------------------

@dataclass
class DepartureWindow:
    """
    Acceptable departure time range for a journey.

    Used as a soft preference in scoring — routes outside the window
    are penalized but not excluded (unless the user explicitly wants
    avoid_overnight=True, which is a hard filter).
    """
    earliest: time                  # e.g., time(6, 0) = 06:00
    latest: time                    # e.g., time(10, 0) = 10:00
    preferred: Optional[time] = None  # ideal departure time within the window


@dataclass
class ArrivalWindow:
    """
    Acceptable arrival time range.

    Useful when the user has a fixed commitment (e.g., hotel check-in at 14:00).
    """
    earliest: time
    latest: time
    preferred: Optional[time] = None


# ---------------------------------------------------------------------------
# Transport leg (single vehicle segment)
# ---------------------------------------------------------------------------

@dataclass
class TransportLeg:
    """
    A single unbroken segment of a journey with one operator and vehicle.

    Multi-leg routes (connecting journeys) have 2+ legs; direct routes have 1.
    """
    origin: str                   # departure city/station
    destination: str              # arrival city/station
    mode: str                     # "train" | "bus" | "flight" | "ferry"
    departure_time: time
    arrival_time: time
    duration_minutes: int
    operator: str                 # e.g., "Indian Railways", "IndiGo", "RedBus"
    service_number: str           # e.g., "12301", "6E-345", "KA-SH-VOLVO"
    vehicle_class: str            # e.g., "3A", "SL", "economy", "business"
    price: Decimal                # per-person price in INR


# ---------------------------------------------------------------------------
# Transport route (complete journey)
# ---------------------------------------------------------------------------

@dataclass
class TransportRoute:
    """
    A complete transport option from origin to destination.

    For direct journeys: len(legs) == 1 and is_direct == True.
    For connecting journeys: len(legs) > 1, total_duration_minutes includes
    layover time, and is_direct == False.

    route_id is provider-scoped: "{provider_name}:{internal_id}"
    This allows the TransportRepository to route get_route() calls back
    to the correct provider.
    """
    route_id: str                      # "{provider}:{id}" e.g. "seed:train_DEL_MUM_001"
    origin: str
    destination: str
    mode: str                          # primary mode (matches first leg)
    legs: list[TransportLeg]
    total_price: Decimal               # sum of leg prices, per person
    total_duration_minutes: int        # door-to-door including layovers
    departure_time: time               # first leg departure
    arrival_time: time                 # last leg arrival
    comfort_score: float               # 0.0–1.0, provider-supplied or derived
    provider_name: str                 # e.g., "seed", "irctc", "redbus"
    operator: str                      # e.g., "Indian Railways", "SpiceJet"
    service_name: str                  # e.g., "Rajdhani Express", "Morning IndiGo"
    service_number: str                # operator code e.g. "12301", "SG-104"
    vehicle_class: str                 # "sleeper" | "3A" | "2A" | "1A" | "economy" | "business"
    is_direct: bool = True
    availability: str = "available"   # "available" | "limited" | "waitlist" | "unknown"
    booking_url: Optional[str] = None
    attributes: dict = field(default_factory=dict)  # flexible provider extras


# ---------------------------------------------------------------------------
# Service output
# ---------------------------------------------------------------------------

@dataclass
class TransportRecommendation:
    """
    Output from TransportService.search().

    Mirrors the shape of RecommendationResult[T] for consistency with
    the hotel/restaurant/attraction recommendation layer.

    selected:     The highest-scored ScoredRoute (None if catalogue is empty).
    alternatives: Up to ALT_N additional routes in descending score order.
    all_scored:   Top-N scored routes (for itinerary builder in Phase 5B).
    fallback_note: Human-readable explanation if fallback criteria were relaxed.
    query_context: Dict snapshot of search parameters (for logging/debugging).
    route_count:  Number of routes retrieved before scoring.
    """
    selected: Optional[ScoredRoute]
    alternatives: list[ScoredRoute]
    all_scored: list[ScoredRoute]
    fallback_note: Optional[str]
    query_context: dict
    route_count: int                       # routes fetched before scoring
