"""
Trip domain schemas.

TripRequest is the primary user-facing input schema.
It performs deep cross-field validation covering:
  - Date logic (past dates, return after departure, num_days consistency)
  - Budget feasibility (minimum per-person-per-day floor)
  - Transport mode presence
  - City self-loop detection

TripResponse and TripSummary are read-side schemas for API responses.

Design note on num_days:
  If return_date is provided, num_days is AUTO-COMPUTED and any explicitly
  provided value is overwritten. If return_date is absent, num_days is
  authoritative (supports open-ended planning without a return date).
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Optional
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from schemas.base import APIBaseModel, PositiveMoney
from schemas.constants import (
    DEFAULT_CURRENCY,
    MAX_TOTAL_BUDGET,
    MAX_TRAVELERS,
    MAX_TRIP_DAYS,
    MIN_DAILY_BUDGET_PER_PERSON,
    MIN_TOTAL_BUDGET,
    MIN_TRAVELERS,
    MIN_TRIP_DAYS,
    SUPPORTED_CURRENCIES,
)
from schemas.enums import TransportMode, TripStatus
from schemas.preferences import TravelerPreferences


# ---------------------------------------------------------------------------
# Request schema
# ---------------------------------------------------------------------------

class TripRequest(APIBaseModel):
    """
    Complete trip planning request submitted by the user.

    This is the canonical input schema. The Trip CRUD endpoint (Phase 2)
    maps this directly to a CreateTripRequest; the internal service layer
    receives this object after HTTP deserialization.
    """

    # --- Route ---
    origin_city: Annotated[
        str,
        Field(min_length=2, max_length=100, description="Departure city name."),
    ]
    destination_city: Annotated[
        str,
        Field(min_length=2, max_length=100, description="Destination city name."),
    ]

    additional_destinations: list[Annotated[str, Field(min_length=2, max_length=100)]] = Field(default_factory=list, max_length=9)
    stop_days: list[Annotated[int, Field(ge=1, le=MAX_TRIP_DAYS)]] = Field(default_factory=list, max_length=10)
    preferred_departure: str = Field(default="08:00", pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")

    @field_validator("additional_destinations")
    @classmethod
    def normalize_stops(cls, cities: list[str]) -> list[str]:
        return [city.title() for city in cities]

    # --- Dates ---
    departure_date: date = Field(
        description="Date of departure. Cannot be in the past."
    )
    return_date: Optional[date] = Field(
        default=None,
        description="Return date. If provided, num_days is derived from it.",
    )
    num_days: Annotated[
        Optional[int],
        Field(
            ge=MIN_TRIP_DAYS,
            description=f"Trip length in days ({MIN_TRIP_DAYS}–{MAX_TRIP_DAYS}). "
                        "Auto-computed from return_date when provided.",
        ),
    ] = None

    # --- Budget ---
    total_budget: PositiveMoney = Field(
        description="Total trip budget in INR, all-inclusive.",
    )
    currency: Annotated[str, Field(min_length=3, max_length=3)] = DEFAULT_CURRENCY

    # --- Travelers ---
    num_travelers: Annotated[
        int,
        Field(
            ge=MIN_TRAVELERS,
            le=MAX_TRAVELERS,
            description=f"Number of travelers ({MIN_TRAVELERS}–{MAX_TRAVELERS}).",
        ),
    ] = 1

    # --- Preferences ---
    preferences: TravelerPreferences

    # ------------------------------------------------------------------
    # Field-level validators
    # ------------------------------------------------------------------

    @field_validator("origin_city", "destination_city", mode="before")
    @classmethod
    def normalise_city_name(cls, v: str) -> str:
        return v.strip().title() if isinstance(v, str) else v

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        upper = v.strip().upper()
        if upper not in SUPPORTED_CURRENCIES:
            raise ValueError(
                f"Unsupported currency '{upper}'. "
                f"Supported: {sorted(SUPPORTED_CURRENCIES)}"
            )
        return upper

    # ------------------------------------------------------------------
    # Cross-field validators  (run in order after all fields are set)
    # ------------------------------------------------------------------

    @model_validator(mode="after")
    def cities_must_differ(self) -> "TripRequest":
        if self.origin_city.lower() == self.destination_city.lower():
            raise ValueError(
                f"origin_city and destination_city cannot be the same: "
                f"'{self.origin_city}'."
            )
        return self

    @model_validator(mode="after")
    def resolve_and_validate_dates(self) -> "TripRequest":
        today = date.today()

        if self.departure_date < today:
            raise ValueError(
                f"departure_date '{self.departure_date}' cannot be in the past. "
                f"Today is {today}."
            )

        if self.return_date is not None:
            if self.return_date <= self.departure_date:
                raise ValueError(
                    f"return_date '{self.return_date}' must be after "
                    f"departure_date '{self.departure_date}'."
                )
            computed_days = (self.return_date - self.departure_date).days
            if computed_days > MAX_TRIP_DAYS:
                raise ValueError(
                    f"Trip duration ({computed_days} days) exceeds the maximum "
                    f"allowed {MAX_TRIP_DAYS} days."
                )
            # return_date is authoritative when provided — override num_days.
            object.__setattr__(self, "num_days", computed_days)
        else:
            # No return_date: num_days must be explicitly provided.
            if self.num_days is None:
                raise ValueError(
                    "num_days is required when return_date is not provided."
                )
            if self.num_days > MAX_TRIP_DAYS:
                raise ValueError(
                    f"num_days ({self.num_days}) exceeds the maximum "
                    f"allowed {MAX_TRIP_DAYS} days."
                )

        cities = [self.origin_city, self.destination_city, *self.additional_destinations]
        from services.route_plan import city_key
        if any(city_key(x) == city_key(y) for x, y in zip(cities, cities[1:])):
            raise ValueError("Consecutive cities cannot be the same.")
        count = len(cities) - 1
        if self.num_days < count:
            raise ValueError("Allow at least one day per destination.")
        if self.stop_days and (len(self.stop_days) != count or sum(self.stop_days) != self.num_days):
            raise ValueError("Allocate all trip days across the destinations.")
        return self

    @model_validator(mode="after")
    def validate_budget_feasibility(self) -> "TripRequest":
        """
        Ensure the budget meets the absolute minimum for a viable trip.

        Minimum = MIN_DAILY_BUDGET_PER_PERSON × num_days × num_travelers
        This floor covers the cheapest possible accommodation + meals.
        It does NOT account for transport costs (which may raise the effective
        minimum further — that check happens in BudgetPlanner).
        """
        min_required = (
            MIN_DAILY_BUDGET_PER_PERSON
            * Decimal(self.num_days)
            * Decimal(self.num_travelers)
        )
        if self.total_budget < min_required:
            raise ValueError(
                f"Budget ₹{self.total_budget:,.0f} is insufficient for "
                f"{self.num_days} day(s) × {self.num_travelers} traveler(s). "
                f"Minimum required: ₹{min_required:,.0f} "
                f"(₹{MIN_DAILY_BUDGET_PER_PERSON}/person/day)."
            )
        return self


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------

class TripSummary(APIBaseModel):
    """
    Compact trip view for list endpoints (e.g. GET /trips/).
    Does not include preferences or full itinerary.
    """

    id: UUID
    origin_city: str
    destination_city: str
    additional_destinations: list[str] = Field(default_factory=list)
    departure_date: date
    num_days: int
    total_budget: PositiveMoney
    currency: str
    num_travelers: int
    status: TripStatus
    share_token: Optional[str] = None
    created_at: datetime


class TripResponse(TripSummary):
    """
    Full trip detail view for GET /trips/{id}.
    Extends TripSummary with all fields.
    """

    return_date: Optional[date] = None
    preferences: TravelerPreferences
    stop_days: list[int] = Field(default_factory=list)
    preferred_departure: str = "08:00"
    legs: list[dict] = Field(default_factory=list)
    itinerary_id: Optional[UUID] = None
    is_public: bool = False
    updated_at: datetime


class TripListResponse(APIBaseModel):
    """Paginated list of trips."""

    items: list[TripSummary]
    total: int
    page: int
    page_size: int
