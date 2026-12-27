"""
Constraint Planning API schemas — Phase 5C.

Request schemas:
  ConstraintBuildRequest    — inputs for POST /constraints/build
  ConstraintValidateRequest — inputs for POST /constraints/validate

Response schemas:
  ConstraintViolationItem    — serialized ConstraintViolation
  TimeConstraintItem         — serialized TimeConstraint
  BudgetConstraintItem       — serialized BudgetConstraint
  MobilityConstraintItem     — serialized MobilityConstraint
  PreferenceConstraintItem   — serialized PreferenceConstraint
  TravelConstraintItem       — serialized TravelConstraint
  AccommodationConstraintItem— serialized AccommodationConstraint
  ConstraintSetResponse      — full build output
  ConstraintValidateResponse — validate-only output
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, Optional

from pydantic import Field, field_validator, model_validator

from schemas.base import APIBaseModel


# ---------------------------------------------------------------------------
# Shared sub-schemas (violation + per-constraint shapes)
# ---------------------------------------------------------------------------

class ConstraintViolationItem(APIBaseModel):
    """
    Serialized form of a ConstraintViolation domain object.

    constraint_type — domain class that produced the violation
    field           — specific field within that constraint
    message         — human-readable explanation
    severity        — "info" | "warning" | "error" | "blocker"
    value           — actual value that triggered the violation (optional)
    expected        — threshold or expected value (optional)
    is_blocking     — True if severity is ERROR or BLOCKER
    """
    constraint_type: str
    field: str
    message: str
    severity: str
    value: Optional[Any] = None
    expected: Optional[Any] = None
    is_blocking: bool


class TimeConstraintItem(APIBaseModel):
    """Serialized TimeConstraint."""
    departure_earliest: Optional[str] = Field(
        default=None,
        description="Earliest acceptable departure time (HH:MM).",
    )
    departure_latest: Optional[str] = Field(
        default=None,
        description="Latest acceptable departure time (HH:MM).",
    )
    arrival_latest: Optional[str] = Field(
        default=None,
        description="Must arrive by this time (HH:MM).",
    )
    avoid_overnight: bool = False
    max_duration_minutes: Optional[int] = None
    preferred_departure: Optional[str] = None


class BudgetConstraintItem(APIBaseModel):
    """Serialized BudgetConstraint."""
    total_budget: Decimal
    transport_budget: Decimal
    accommodation_daily: Optional[Decimal] = None
    food_daily: Optional[Decimal] = None
    activities_daily: Optional[Decimal] = None
    local_travel_daily: Optional[Decimal] = None
    shopping_budget: Optional[Decimal] = None
    emergency_reserve: Decimal
    misc_budget: Optional[Decimal] = None
    currency: str = "INR"
    spendable_budget: Decimal


class MobilityConstraintItem(APIBaseModel):
    """Serialized MobilityConstraint."""
    requires_wheelchair_access: bool = False
    requires_elevator: bool = False
    requires_ground_floor: bool = False
    max_walking_minutes: Optional[int] = None
    avoids_stairs: bool = False
    notes: Optional[str] = None
    has_mobility_restrictions: bool


class PreferenceConstraintItem(APIBaseModel):
    """Serialized PreferenceConstraint."""
    dietary_restrictions: list[str]
    interests: list[str]
    pace: str
    seat_class_preference: Optional[str] = None
    activities_per_day: int
    is_vegetarian_or_stricter: bool
    requires_halal: bool


class TravelConstraintItem(APIBaseModel):
    """Serialized TravelConstraint."""
    allowed_modes: list[str]
    preferred_modes: list[str]
    direct_only: bool = False
    max_connections: Optional[int] = None
    allows_flight: bool
    allows_train: bool
    allows_bus: bool
    mode_count: int


class AccommodationConstraintItem(APIBaseModel):
    """Serialized AccommodationConstraint."""
    style: str
    min_rating: float
    max_price_per_night: Optional[Decimal] = None
    requires_accessibility: bool = False
    is_budget_tier: bool
    is_luxury_tier: bool


# ---------------------------------------------------------------------------
# Build request
# ---------------------------------------------------------------------------

class TransportSummaryInput(APIBaseModel):
    """
    Summary of a TransportRecommendation for the build endpoint.

    All fields are optional — omit entirely if transport search was not run.
    """
    transport_feasible: bool = Field(
        default=True,
        description="False if no transport route exists for the requested modes/date.",
    )
    has_fallback: bool = Field(
        default=False,
        description="True if the recommendation relaxed mode restrictions.",
    )
    selected_mode: Optional[str] = Field(
        default=None,
        description="Primary mode of the best-scored route (e.g. 'train').",
    )
    selected_route_cost: Optional[Decimal] = Field(
        default=None,
        ge=0,
        description="Total cost of selected route per person (INR).",
    )


class BudgetSummaryInput(APIBaseModel):
    """
    Summary of a BudgetAllocation for the build endpoint.

    All daily amounts are totals for ALL travelers combined.
    """
    total_budget: Decimal = Field(gt=0, description="Total trip budget (INR).")
    transport_budget: Decimal = Field(ge=0, description="Transport allocation (INR).")
    accommodation_daily: Optional[Decimal] = Field(
        default=None, ge=0,
        description="Daily accommodation budget, all travelers (INR).",
    )
    food_daily: Optional[Decimal] = Field(
        default=None, ge=0,
        description="Daily food budget, all travelers (INR).",
    )
    activities_daily: Optional[Decimal] = Field(
        default=None, ge=0,
        description="Daily activities budget, all travelers (INR).",
    )
    local_travel_daily: Optional[Decimal] = Field(
        default=None, ge=0,
        description="Daily local travel budget, all travelers (INR).",
    )
    shopping_budget: Optional[Decimal] = Field(
        default=None, ge=0,
        description="Total shopping budget for the trip (INR).",
    )
    emergency_reserve: Decimal = Field(
        ge=0,
        description="Protected emergency reserve (INR). Must be >= ₹500.",
    )
    misc_budget: Optional[Decimal] = Field(
        default=None, ge=0,
        description="Miscellaneous budget for the trip (INR).",
    )
    is_feasible: bool = Field(
        default=True,
        description="False if the budget allocation is infeasible.",
    )
    feasibility_message: Optional[str] = Field(
        default=None,
        description="Human-readable reason when is_feasible=False.",
    )
    fit_score: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Budget fit score [0.0–1.0] from BudgetAllocator.",
    )
    currency: str = Field(default="INR", min_length=3, max_length=3)


class PreferenceSummaryInput(APIBaseModel):
    """
    Flattened traveler preferences for the build endpoint.
    """
    transport_modes: list[str] = Field(
        min_length=1,
        description="At least one transport mode (e.g. ['train', 'flight']).",
    )
    dietary: list[str] = Field(
        default_factory=list,
        description="Dietary restriction strings. Empty = no restrictions.",
    )
    interests: list[str] = Field(
        default_factory=list,
        description="Travel interest strings. Empty = generic ranking.",
    )
    pace: str = Field(
        default="moderate",
        description="'relaxed' | 'moderate' | 'packed'",
    )
    accommodation_style: str = Field(
        default="mid_range",
        description="Accommodation tier (e.g. 'backpacker', 'mid_range', 'luxury').",
    )
    seat_class: Optional[str] = Field(
        default=None,
        description="Preferred seat/cabin class (None = cheapest).",
    )
    mobility_notes: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Free-text accessibility requirements.",
    )
    direct_only: bool = Field(
        default=False,
        description="True to enforce direct journeys only.",
    )
    max_connections: Optional[int] = Field(
        default=None,
        ge=0,
        description="Maximum number of connections allowed.",
    )

    @field_validator("transport_modes")
    @classmethod
    def normalise_modes(cls, modes: list[str]) -> list[str]:
        """Deduplicate and lowercase transport modes."""
        seen: set[str] = set()
        result = []
        for m in modes:
            key = m.lower().strip()
            if key not in seen:
                seen.add(key)
                result.append(key)
        return result


class ConstraintBuildRequest(APIBaseModel):
    """
    Full request for POST /api/v1/constraints/build.

    Accepts all inputs needed to produce a ConstraintSet:
      - Trip identity (origin, destination, dates, travelers)
      - Traveler preferences (modes, dietary, accommodation_style, etc.)
      - Budget allocation summary (from BudgetAllocator output)
      - Optional transport recommendation summary
    """
    # Trip identity
    trip_id: Optional[str] = Field(
        default=None,
        description="Optional trip UUID for traceability.",
    )
    origin_city: str = Field(
        min_length=2,
        max_length=100,
        description="Departure city name.",
    )
    destination_city: str = Field(
        min_length=2,
        max_length=100,
        description="Destination city name.",
    )
    departure_date: date = Field(
        description="Date of departure.",
    )
    num_days: int = Field(
        ge=1,
        le=90,
        description="Trip length in days.",
    )
    num_travelers: int = Field(
        ge=1,
        le=50,
        description="Number of travelers.",
    )

    # Sub-inputs
    preferences: PreferenceSummaryInput
    budget: BudgetSummaryInput
    transport: Optional[TransportSummaryInput] = Field(
        default=None,
        description="Transport recommendation summary. Omit if not yet searched.",
    )

    @field_validator("origin_city", "destination_city", mode="before")
    @classmethod
    def normalise_city(cls, v: str) -> str:
        return v.strip().title()

    @model_validator(mode="after")
    def cities_must_differ(self) -> "ConstraintBuildRequest":
        if self.origin_city.lower() == self.destination_city.lower():
            raise ValueError(
                f"origin_city and destination_city must differ: '{self.origin_city}'."
            )
        return self


# ---------------------------------------------------------------------------
# Validate request
# ---------------------------------------------------------------------------

class ConstraintValidateRequest(APIBaseModel):
    """
    Request for POST /api/v1/constraints/validate.

    Accepts a ConstraintSet-shaped payload and re-validates cross-constraint
    consistency rules against it.

    This is used to validate a ConstraintSet that was built elsewhere
    (e.g., reconstructed from storage or received from another service).
    """
    trip_id: Optional[str] = None
    origin_city: str = Field(min_length=2, max_length=100)
    destination_city: str = Field(min_length=2, max_length=100)
    departure_date: date
    num_days: int = Field(ge=1)
    num_travelers: int = Field(ge=1)

    # Sub-constraints (mirrors ConstraintSet structure)
    total_budget: Decimal = Field(gt=0)
    transport_budget: Decimal = Field(ge=0)
    accommodation_daily: Optional[Decimal] = None
    emergency_reserve: Decimal = Field(ge=0)
    allowed_modes: list[str] = Field(min_length=0, default_factory=list)
    direct_only: bool = False
    requires_wheelchair_access: bool = False
    requires_elevator: bool = False
    requires_ground_floor: bool = False
    max_price_per_night: Optional[Decimal] = None


# ---------------------------------------------------------------------------
# Build response
# ---------------------------------------------------------------------------

class ConstraintSetResponse(APIBaseModel):
    """
    Response for POST /api/v1/constraints/build.

    Contains the full ConstraintSet produced by ConstraintEngine.build_constraints().
    """
    trip_id: Optional[str] = None
    origin_city: str
    destination_city: str
    departure_date: date
    num_days: int
    num_travelers: int

    # All six sub-constraints
    time_constraint: TimeConstraintItem
    budget_constraint: BudgetConstraintItem
    mobility_constraint: MobilityConstraintItem
    preference_constraint: PreferenceConstraintItem
    travel_constraint: TravelConstraintItem
    accommodation_constraint: AccommodationConstraintItem

    # Validity
    is_valid: bool = Field(description="False iff any violation has ERROR or BLOCKER severity.")
    has_warnings: bool = Field(description="True if any violation has WARNING or INFO severity.")
    violations: list[ConstraintViolationItem]
    violation_count: int
    summary: str = Field(description="One-line human-readable status.")


# ---------------------------------------------------------------------------
# Validate response
# ---------------------------------------------------------------------------

class ConstraintValidateResponse(APIBaseModel):
    """
    Response for POST /api/v1/constraints/validate.

    Contains only the re-validation result — not the full ConstraintSet.
    """
    is_valid: bool = Field(description="False if any cross-constraint violation is ERROR or BLOCKER.")
    has_warnings: bool = Field(description="True if any violation is WARNING or INFO.")
    violations: list[ConstraintViolationItem]
    violation_count: int
    summary: str
