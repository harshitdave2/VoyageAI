"""
Constraint Planning domain models — Phase 5C.

The ConstraintSet is the unified source of truth produced by ConstraintEngine.
It aggregates all constraints derived from:
  - TripRequest      → route, dates, traveler count
  - TravelerPreferences → modes, dietary, pace, mobility
  - BudgetAllocation → per-category money limits
  - TransportRecommendation → selected route, feasibility

Core types (in dependency order):
  ConstraintSeverity     — INFO / WARNING / ERROR / BLOCKER
  ConstraintViolation    — a single failed check with severity + context
  TimeConstraint         — departure/arrival windows, duration limits
  BudgetConstraint       — per-category spend limits (Decimal, INR)
  MobilityConstraint     — accessibility requirements
  PreferenceConstraint   — dietary, interests, pace
  TravelConstraint       — allowed transport modes, direct-only flag
  AccommodationConstraint— style tier, price ceiling, accessibility
  ConstraintSet          — immutable aggregate of all constraints + violations

Design principles:
  - All constraint objects are frozen dataclasses (immutable after creation).
  - All monetary values are Decimal (INR). No float arithmetic in money.
  - ConstraintSet.is_valid is False iff any violation has severity ERROR or BLOCKER.
  - ConstraintSet.has_warnings is True iff any violation has severity WARNING or INFO.
  - Builders are the only source of violations — the engine collects them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time
from decimal import Decimal
from enum import Enum
from typing import Any, Optional


# ---------------------------------------------------------------------------
# Severity enum
# ---------------------------------------------------------------------------

class ConstraintSeverity(str, Enum):
    """
    Severity levels for constraint violations.

    INFO    — Informational note; does not affect itinerary validity.
    WARNING — Soft constraint violation; best-effort compliance.
    ERROR   — Hard constraint violation; must be fixed for a valid itinerary.
    BLOCKER — Unsolvable conflict; itinerary cannot be generated at all.

    is_valid = no ERRORs and no BLOCKERs.
    """
    INFO    = "info"
    WARNING = "warning"
    ERROR   = "error"
    BLOCKER = "blocker"


# Severities that make the constraint set invalid (itinerary cannot proceed)
_INVALID_SEVERITIES: frozenset[ConstraintSeverity] = frozenset({
    ConstraintSeverity.ERROR,
    ConstraintSeverity.BLOCKER,
})

# Severities that produce warnings but keep the set valid
_WARNING_SEVERITIES: frozenset[ConstraintSeverity] = frozenset({
    ConstraintSeverity.INFO,
    ConstraintSeverity.WARNING,
})


# ---------------------------------------------------------------------------
# ConstraintViolation
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ConstraintViolation:
    """
    A single failed constraint check.

    constraint_type — the class name of the constraint that was violated
                      (e.g. "BudgetConstraint", "TravelConstraint")
    field           — the specific field within that constraint
    message         — human-readable explanation
    severity        — how serious the violation is
    value           — the actual value that triggered the violation (optional)
    expected        — what was expected / the threshold (optional)
    """
    constraint_type: str
    field: str
    message: str
    severity: ConstraintSeverity
    value: Any = None
    expected: Any = None

    @property
    def is_blocking(self) -> bool:
        """True if this violation prevents itinerary generation."""
        return self.severity in _INVALID_SEVERITIES

    @property
    def is_warning_only(self) -> bool:
        """True if this violation is informational only (does not block)."""
        return self.severity in _WARNING_SEVERITIES


# ---------------------------------------------------------------------------
# TimeConstraint
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TimeConstraint:
    """
    Temporal restrictions on transport and scheduling.

    All times are naive (assumed UTC+5:30 / IST for Indian routes).
    None values mean "no restriction".
    """
    departure_earliest: Optional[time] = None   # Earliest acceptable departure
    departure_latest: Optional[time] = None     # Latest acceptable departure
    arrival_latest: Optional[time] = None       # Must arrive by this time
    avoid_overnight: bool = False               # Exclude overnight journeys
    max_duration_minutes: Optional[int] = None  # Hard cap on journey length
    preferred_departure: Optional[time] = None  # Ideal time (soft preference)

    def has_departure_window(self) -> bool:
        return self.departure_earliest is not None and self.departure_latest is not None

    def has_arrival_constraint(self) -> bool:
        return self.arrival_latest is not None


# ---------------------------------------------------------------------------
# BudgetConstraint (constraint layer — not the allocation domain object)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class BudgetConstraint:
    """
    Per-category spending limits derived from BudgetAllocation.

    All amounts are TOTAL for all travelers combined, in INR.
    Per-person figures are derivable by dividing by num_travelers.

    daily_* fields are per-day totals (all travelers).
    transport_budget is a one-time total (not daily).
    emergency_reserve is the protected floor (must not be spent).
    """
    total_budget: Decimal
    transport_budget: Decimal
    accommodation_daily: Optional[Decimal]   # Per day, all travelers
    food_daily: Optional[Decimal]            # Per day, all travelers
    activities_daily: Optional[Decimal]      # Per day, all travelers
    local_travel_daily: Optional[Decimal]    # Per day, all travelers
    shopping_budget: Optional[Decimal]       # Total for trip
    emergency_reserve: Decimal               # Protected floor
    misc_budget: Optional[Decimal]           # Total for trip
    currency: str = "INR"

    @property
    def spendable_budget(self) -> Decimal:
        """Total budget minus the protected emergency reserve."""
        return self.total_budget - self.emergency_reserve

    @property
    def accommodation_total(self) -> Optional[Decimal]:
        """Total accommodation budget for the trip (requires num_days from ConstraintSet)."""
        return self.accommodation_daily  # consumer multiplies by num_days


# ---------------------------------------------------------------------------
# MobilityConstraint
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class MobilityConstraint:
    """
    Accessibility and mobility requirements.

    Derived from TravelerPreferences.mobility_notes (free text).
    The constraint engine does basic keyword extraction; detailed
    accessibility matching is deferred to the content layer (Phase 5D+).
    """
    requires_wheelchair_access: bool = False
    requires_elevator: bool = False
    requires_ground_floor: bool = False
    max_walking_minutes: Optional[int] = None   # Hard cap per leg
    avoids_stairs: bool = False
    notes: Optional[str] = None                  # Original free-text

    @property
    def has_mobility_restrictions(self) -> bool:
        return any([
            self.requires_wheelchair_access,
            self.requires_elevator,
            self.requires_ground_floor,
            self.max_walking_minutes is not None,
            self.avoids_stairs,
        ])


# ---------------------------------------------------------------------------
# PreferenceConstraint
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class PreferenceConstraint:
    """
    Traveler preferences that influence content filtering and scoring.

    dietary_restrictions — list of string values (e.g. ["vegan", "gluten_free"])
    interests            — list of string values (e.g. ["heritage", "food"])
    pace                 — "relaxed" | "moderate" | "packed"
    seat_class           — preferred seat/cabin class (None = cheapest)
    has_no_dietary_restrictions — True when dietary_restrictions is empty
    has_no_interests     — True when interests is empty (AI uses generic ranking)
    """
    dietary_restrictions: tuple[str, ...]       # Immutable for frozen dataclass
    interests: tuple[str, ...]
    pace: str                                    # "relaxed" | "moderate" | "packed"
    seat_class_preference: Optional[str] = None

    @property
    def has_no_dietary_restrictions(self) -> bool:
        return len(self.dietary_restrictions) == 0

    @property
    def has_no_interests(self) -> bool:
        return len(self.interests) == 0

    @property
    def is_vegetarian_or_stricter(self) -> bool:
        veg_flags = {"vegetarian", "vegan", "jain"}
        return bool(set(self.dietary_restrictions) & veg_flags)

    @property
    def requires_halal(self) -> bool:
        return "halal" in self.dietary_restrictions

    @property
    def activities_per_day(self) -> int:
        """Approximate number of activities per day based on pace."""
        return {"relaxed": 2, "moderate": 4, "packed": 6}.get(self.pace, 4)


# ---------------------------------------------------------------------------
# TravelConstraint
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TravelConstraint:
    """
    Transport mode restrictions.

    allowed_modes — modes the user is willing to use (from preferences)
    preferred_modes — subset of allowed_modes in order of preference
    direct_only   — if True, no multi-leg connecting journeys
    max_connections — maximum number of connections allowed (None = unlimited)
    """
    allowed_modes: tuple[str, ...]       # At least one must be present
    preferred_modes: tuple[str, ...]     # Ordered preference list
    direct_only: bool = False
    max_connections: Optional[int] = None

    @property
    def allows_flight(self) -> bool:
        return "flight" in self.allowed_modes

    @property
    def allows_train(self) -> bool:
        return "train" in self.allowed_modes

    @property
    def allows_bus(self) -> bool:
        return "bus" in self.allowed_modes

    @property
    def mode_count(self) -> int:
        return len(self.allowed_modes)


# ---------------------------------------------------------------------------
# AccommodationConstraint
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AccommodationConstraint:
    """
    Accommodation requirements derived from preferences and budget.

    style            — accommodation tier ("backpacker"/"mid_range"/"luxury")
    min_rating       — minimum star/rating threshold for the tier
    max_price_per_night — derived from accommodation_daily / num_travelers
    requires_accessibility — flag if mobility constraints demand it
    """
    style: str                                  # Budget strategy tier name
    min_rating: float                           # 0.0–5.0
    max_price_per_night: Optional[Decimal]      # Per room (not per person)
    requires_accessibility: bool = False

    @property
    def is_budget_tier(self) -> bool:
        return self.style in ("backpacker", "hostel", "budget")

    @property
    def is_luxury_tier(self) -> bool:
        return self.style in ("luxury", "premium")


# ---------------------------------------------------------------------------
# ConstraintSet — the unified output
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ConstraintSet:
    """
    The complete, immutable set of constraints for a trip planning request.

    Produced by ConstraintEngine.build_constraints().
    Consumed by the itinerary generator (Phase 5D+).

    All six constraint sub-objects are always present (never None).
    Violations is an ordered list — builders append in source order.

    is_valid: no ERROR or BLOCKER violations.
    has_warnings: one or more WARNING or INFO violations (but is_valid may be True).
    metadata: build provenance (timestamps, source versions, etc.)
    """
    # Trip identity
    trip_id: Optional[str]
    origin_city: str
    destination_city: str
    departure_date: date
    num_days: int
    num_travelers: int

    # The six constraint sub-objects
    time_constraint: TimeConstraint
    budget_constraint: BudgetConstraint
    mobility_constraint: MobilityConstraint
    preference_constraint: PreferenceConstraint
    travel_constraint: TravelConstraint
    accommodation_constraint: AccommodationConstraint

    # Validation state
    violations: tuple[ConstraintViolation, ...]   # All violations across all builders
    is_valid: bool                                 # No ERROR or BLOCKER violations
    has_warnings: bool                             # Has WARNING or INFO violations
    metadata: dict = field(default_factory=dict, hash=False, compare=False)

    # ------------------------------------------------------------------
    # Convenience accessors
    # ------------------------------------------------------------------

    @property
    def blockers(self) -> list[ConstraintViolation]:
        return [v for v in self.violations if v.severity == ConstraintSeverity.BLOCKER]

    @property
    def errors(self) -> list[ConstraintViolation]:
        return [v for v in self.violations if v.severity == ConstraintSeverity.ERROR]

    @property
    def warnings(self) -> list[ConstraintViolation]:
        return [v for v in self.violations if v.severity == ConstraintSeverity.WARNING]

    @property
    def infos(self) -> list[ConstraintViolation]:
        return [v for v in self.violations if v.severity == ConstraintSeverity.INFO]

    @property
    def violation_count(self) -> int:
        return len(self.violations)

    @property
    def blocker_count(self) -> int:
        return len(self.blockers)

    @property
    def summary(self) -> str:
        """One-line human-readable status."""
        if not self.is_valid:
            n_block = self.blocker_count
            n_err = len(self.errors)
            parts = []
            if n_block:
                parts.append(f"{n_block} blocker(s)")
            if n_err:
                parts.append(f"{n_err} error(s)")
            return f"INVALID — {', '.join(parts)}."
        if self.has_warnings:
            return f"Valid with {len(self.warnings)} warning(s)."
        return "Valid — no violations."


# ---------------------------------------------------------------------------
# Factory helpers (used by ConstraintEngine)
# ---------------------------------------------------------------------------

def _compute_is_valid(violations: list[ConstraintViolation]) -> bool:
    """True if there are no ERROR or BLOCKER violations."""
    return not any(v.severity in _INVALID_SEVERITIES for v in violations)


def _compute_has_warnings(violations: list[ConstraintViolation]) -> bool:
    """True if any violation is WARNING or INFO."""
    return any(v.severity in _WARNING_SEVERITIES for v in violations)


def build_constraint_set(
    *,
    trip_id: Optional[str],
    origin_city: str,
    destination_city: str,
    departure_date: date,
    num_days: int,
    num_travelers: int,
    time_constraint: TimeConstraint,
    budget_constraint: BudgetConstraint,
    mobility_constraint: MobilityConstraint,
    preference_constraint: PreferenceConstraint,
    travel_constraint: TravelConstraint,
    accommodation_constraint: AccommodationConstraint,
    violations: list[ConstraintViolation],
    metadata: Optional[dict] = None,
) -> ConstraintSet:
    """
    Factory that computes is_valid and has_warnings from violations,
    then constructs the frozen ConstraintSet.
    """
    is_valid = _compute_is_valid(violations)
    has_warnings = _compute_has_warnings(violations)
    return ConstraintSet(
        trip_id=trip_id,
        origin_city=origin_city,
        destination_city=destination_city,
        departure_date=departure_date,
        num_days=num_days,
        num_travelers=num_travelers,
        time_constraint=time_constraint,
        budget_constraint=budget_constraint,
        mobility_constraint=mobility_constraint,
        preference_constraint=preference_constraint,
        travel_constraint=travel_constraint,
        accommodation_constraint=accommodation_constraint,
        violations=tuple(violations),
        is_valid=is_valid,
        has_warnings=has_warnings,
        metadata=metadata or {},
    )
