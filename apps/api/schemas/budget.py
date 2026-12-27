"""
Budget domain schemas.

Covers the full budget lifecycle:
  BudgetRequest    — what the user asks for
  BudgetAllocation — what the system plans to spend per category
  DailyBudget      — per-day breakdown within the allocation
  BudgetSummary    — compact read-only view for responses

Validation rules:
  - Total budget must meet the per-person-per-day floor
  - Total budget must not exceed the maximum ceiling
  - Allocation percentages must sum to ≤ 1.0
  - Buffer must be ≥ 0

All monetary values are in INR with 2 decimal places.
"""

from decimal import Decimal
from typing import Annotated, Optional

from pydantic import Field, model_validator

from schemas.base import APIBaseModel, MoneyAmount, PositiveMoney
from schemas.constants import (
    BUDGET_HOTEL_MAX,
    MID_RANGE_HOTEL_MAX,
    MIN_DAILY_BUDGET_PER_PERSON,
)
from schemas.enums import BudgetBucket


# Sub-budget daily field type: allows zero up to MAX_TOTAL_BUDGET.
# Different from MoneyAmount (which has ge=MIN_TOTAL_BUDGET=500).
# Activities/misc/transport per day can legitimately be ₹0.
SubBudgetAmount = Annotated[
    Decimal,
    Field(
        ge=Decimal("0"),
        decimal_places=2,
        description="Non-negative daily sub-budget amount in INR.",
    ),
]


# ---------------------------------------------------------------------------
# Request-side
# ---------------------------------------------------------------------------

class BudgetRequest(APIBaseModel):
    """
    User-facing budget input.

    Intentionally minimal — the system derives allocations internally.
    The feasibility check lives on TripRequest (where num_days and
    num_travelers are also available) rather than here.
    """

    total: PositiveMoney = Field(
        description="Total trip budget in INR, inclusive of all expenses.",
        examples=[25000],
    )
    currency: Annotated[str, Field(min_length=3, max_length=3)] = "INR"

    @classmethod
    def from_scalar(cls, amount: Decimal, currency: str = "INR") -> "BudgetRequest":
        return cls(total=amount, currency=currency)


# ---------------------------------------------------------------------------
# Internal / response-side
# ---------------------------------------------------------------------------

class DailyBudget(APIBaseModel):
    """
    Per-day budget breakdown. One entry per day in the itinerary.

    All fields are estimated — actual spend is tracked post-trip (Phase 4+).
    """

    day: Annotated[int, Field(ge=1, description="Day number (1-indexed).")]
    transport: SubBudgetAmount = Decimal("0")
    hotel: SubBudgetAmount
    food: SubBudgetAmount
    activities: SubBudgetAmount
    misc: SubBudgetAmount

    @property
    def total(self) -> Decimal:
        return self.transport + self.hotel + self.food + self.activities + self.misc


class BudgetAllocation(APIBaseModel):
    """
    System-computed budget distribution across all categories.

    Produced by BudgetPlanner and attached to ItineraryResponse.
    All per-night / per-day values are per-person figures.
    """

    total_budget: PositiveMoney
    currency: str = "INR"

    # Fixed costs
    transport_budget: MoneyAmount = Field(
        description="Total allocated for all transport legs (round-trip)."
    )

    # Per-night / per-day figures
    hotel_per_night: MoneyAmount = Field(
        description="Budget per hotel night (not per person)."
    )
    food_per_day: MoneyAmount = Field(
        description="Total daily food budget for all travelers."
    )
    activities_per_day: MoneyAmount = Field(
        description="Total daily activities/entry-fee budget."
    )
    misc_per_day: MoneyAmount = Field(
        description="Daily miscellaneous allowance (tips, local transport, etc.)."
    )
    buffer_amount: MoneyAmount = Field(
        description="Emergency buffer (not allocated to any category)."
    )

    price_bucket: BudgetBucket = Field(
        description="Coarse tier derived from hotel_per_night."
    )

    daily_breakdown: list[DailyBudget] = Field(
        description="Per-day estimated spend, ordered by day number."
    )

    # Feasibility
    is_feasible: bool = Field(
        description="False if the budget cannot support a minimal trip."
    )
    feasibility_message: Optional[str] = Field(
        default=None,
        description="Human-readable reason when is_feasible is False.",
    )

    @property
    def total_accommodation_budget(self) -> Decimal:
        return sum(d.hotel for d in self.daily_breakdown)

    @property
    def total_food_budget(self) -> Decimal:
        return sum(d.food for d in self.daily_breakdown)

    @classmethod
    def derive_bucket(cls, hotel_per_night: Decimal) -> BudgetBucket:
        """Classify a hotel nightly rate into a BudgetBucket."""
        if hotel_per_night <= BUDGET_HOTEL_MAX:
            return BudgetBucket.BUDGET
        if hotel_per_night <= MID_RANGE_HOTEL_MAX:
            return BudgetBucket.MID_RANGE
        return BudgetBucket.LUXURY


class BudgetSummary(APIBaseModel):
    """
    Compact budget view for list endpoints.
    Does not include the full daily_breakdown.
    """

    total_budget: PositiveMoney
    currency: str
    transport_budget: MoneyAmount
    accommodation_budget: MoneyAmount
    food_budget: MoneyAmount
    activities_budget: MoneyAmount
    price_bucket: BudgetBucket
    is_feasible: bool

    @classmethod
    def from_allocation(cls, alloc: BudgetAllocation) -> "BudgetSummary":
        return cls(
            total_budget=alloc.total_budget,
            currency=alloc.currency,
            transport_budget=alloc.transport_budget,
            accommodation_budget=alloc.total_accommodation_budget,
            food_budget=alloc.total_food_budget,
            activities_budget=sum(d.activities for d in alloc.daily_breakdown),
            price_bucket=alloc.price_bucket,
            is_feasible=alloc.is_feasible,
        )
