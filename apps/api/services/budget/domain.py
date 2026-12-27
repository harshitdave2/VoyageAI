"""
Budget Allocation domain models — Phase 5B.

Core types:
  BudgetCategory        — enum of 8 spending categories
  BudgetConstraint      — hard rule applied to a category (min/max/fixed)
  AllocationDetail      — amount + fraction + explanation for one category
  BudgetProfile         — complete user input to drive the allocator
  BudgetAllocation      — allocator output: all categories + metadata
  BudgetRecommendation  — service output with ranked strategies + best allocation

Design principles:
  - All monetary values are Python Decimal for deterministic arithmetic.
  - No float arithmetic anywhere in this domain.
  - All allocations sum exactly to total_budget (enforced by allocator).
  - EMERGENCY reserve is always protected — never zero even for luxury budgets.
  - future_itinerary_compatible: BudgetAllocation can be consumed directly
    by an itinerary engine without modification.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Optional


# ---------------------------------------------------------------------------
# Category enum
# ---------------------------------------------------------------------------

class BudgetCategory(str, Enum):
    """
    The 8 canonical spending categories for a travel budget.

    Order matters for display (most to least significant spend).
    Never reorder — consumer code may iterate in definition order.
    """
    ACCOMMODATION  = "accommodation"   # Hotel / guesthouse
    TRANSPORT      = "transport"       # Inter-city travel (train, flight, bus)
    FOOD           = "food"            # All meals + beverages
    ACTIVITIES     = "activities"      # Entry fees, tours, experiences
    LOCAL_TRAVEL   = "local_travel"    # Intra-city: metro, auto, taxi
    SHOPPING       = "shopping"        # Souvenirs, clothes, etc.
    EMERGENCY      = "emergency"       # Protected reserve — never reallocated
    MISC           = "misc"            # Everything else (tips, laundry, etc.)


# Short display labels for human-readable reasons
CATEGORY_LABELS: dict[BudgetCategory, str] = {
    BudgetCategory.ACCOMMODATION: "Accommodation",
    BudgetCategory.TRANSPORT: "Transport",
    BudgetCategory.FOOD: "Food & Dining",
    BudgetCategory.ACTIVITIES: "Activities & Entry",
    BudgetCategory.LOCAL_TRAVEL: "Local Travel",
    BudgetCategory.SHOPPING: "Shopping",
    BudgetCategory.EMERGENCY: "Emergency Reserve",
    BudgetCategory.MISC: "Miscellaneous",
}


# ---------------------------------------------------------------------------
# BudgetConstraint
# ---------------------------------------------------------------------------

@dataclass
class BudgetConstraint:
    """
    A hard rule applied to a specific budget category.

    Only one of (min_amount, max_amount, fixed_amount) should be set per
    category — the allocator respects all three but fixed takes precedence.

    Constraints are provided by the user and merged with strategy defaults
    before allocation. Strategy defaults are soft; user constraints are hard.
    """
    category: BudgetCategory
    min_amount: Optional[Decimal] = None   # Must allocate at least this much
    max_amount: Optional[Decimal] = None   # Must not allocate more than this
    fixed_amount: Optional[Decimal] = None # Allocate exactly this (overrides percentages)
    reason: str = ""                       # Why this constraint exists

    def __post_init__(self) -> None:
        if self.fixed_amount is not None and (
            self.min_amount is not None or self.max_amount is not None
        ):
            raise ValueError(
                f"BudgetConstraint for {self.category}: "
                "fixed_amount cannot be combined with min_amount or max_amount."
            )
        if (
            self.min_amount is not None
            and self.max_amount is not None
            and self.min_amount > self.max_amount
        ):
            raise ValueError(
                f"BudgetConstraint for {self.category}: "
                f"min_amount ({self.min_amount}) > max_amount ({self.max_amount})."
            )


# ---------------------------------------------------------------------------
# AllocationDetail
# ---------------------------------------------------------------------------

@dataclass
class AllocationDetail:
    """
    Computed allocation for a single budget category.

    amount + fraction together allow the consumer to render either
    absolute or percentage-based views without re-computing.
    """
    category: BudgetCategory
    amount: Decimal                 # INR, 2 decimal places
    fraction: Decimal               # share of total budget [0, 1]
    daily_amount: Optional[Decimal] # amount / num_days (None for fixed costs)
    reason: str                     # why this amount was chosen


# ---------------------------------------------------------------------------
# BudgetProfile (input)
# ---------------------------------------------------------------------------

@dataclass
class BudgetProfile:
    """
    All information the BudgetAllocator needs to produce an allocation.

    The profile is a snapshot — it does not change after creation.
    It mirrors the relevant fields from TripRequest / TravelerPreferences.
    """
    total_budget: Decimal                       # Total INR, must be > 0
    num_days: int                               # Trip duration in days (≥ 1)
    num_travelers: int                          # Head count (≥ 1)
    accommodation_style: str                    # "backpacker" | "mid_range" | "luxury"
    city: str = ""                              # Destination city (for context only)
    include_transport: bool = True              # Whether inter-city transport is in scope
    known_transport_cost: Optional[Decimal] = None  # Pre-known transport total (overrides estimate)
    constraints: list[BudgetConstraint] = field(default_factory=list)
    currency: str = "INR"

    def __post_init__(self) -> None:
        if self.total_budget <= Decimal("0"):
            raise ValueError("total_budget must be positive.")
        if self.num_days < 1:
            raise ValueError("num_days must be ≥ 1.")
        if self.num_travelers < 1:
            raise ValueError("num_travelers must be ≥ 1.")

    @property
    def budget_per_person(self) -> Decimal:
        return (self.total_budget / Decimal(self.num_travelers)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    @property
    def budget_per_person_per_day(self) -> Decimal:
        return (
            self.total_budget / Decimal(self.num_travelers) / Decimal(self.num_days)
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------------------
# BudgetAllocation (output of Allocator)
# ---------------------------------------------------------------------------

@dataclass
class BudgetAllocation:
    """
    Complete budget allocation produced by BudgetAllocator.

    All amounts are total (for all travelers combined).
    Per-person figures are derivable by dividing by num_travelers.

    Itinerary engine compatibility:
      - Access any category by: allocation.get(BudgetCategory.ACCOMMODATION)
      - Daily amounts already computed on AllocationDetail.daily_amount
      - strategy_name tells the itinerary engine which tier was used
    """
    profile: BudgetProfile
    strategy_name: str                          # "backpacker" | "mid_range" | "luxury"
    details: dict[BudgetCategory, AllocationDetail]
    is_feasible: bool                           # False if budget too small
    feasibility_message: Optional[str]          # Human-readable reason when not feasible
    allocation_notes: list[str]                 # Explanations for non-obvious decisions
    total_allocated: Decimal                    # Must equal profile.total_budget

    def get(self, category: BudgetCategory) -> AllocationDetail:
        """Get AllocationDetail for a category. Raises KeyError if missing."""
        return self.details[category]

    def amount(self, category: BudgetCategory) -> Decimal:
        """Convenience: return just the amount for a category."""
        return self.details[category].amount

    def daily_amount(self, category: BudgetCategory) -> Optional[Decimal]:
        """Convenience: return the daily_amount for a category."""
        return self.details[category].daily_amount

    @property
    def accommodation_total(self) -> Decimal:
        return self.amount(BudgetCategory.ACCOMMODATION)

    @property
    def transport_total(self) -> Decimal:
        return self.amount(BudgetCategory.TRANSPORT)

    @property
    def food_total(self) -> Decimal:
        return self.amount(BudgetCategory.FOOD)

    @property
    def emergency_reserve(self) -> Decimal:
        return self.amount(BudgetCategory.EMERGENCY)

    @property
    def per_person_per_day(self) -> Decimal:
        """Total budget per person per day (gross, not category-specific)."""
        return self.profile.budget_per_person_per_day


# ---------------------------------------------------------------------------
# BudgetRecommendation (output of Service)
# ---------------------------------------------------------------------------

@dataclass
class BudgetRecommendation:
    """
    Service-level output wrapping an allocation with recommendations.

    selected is the best allocation for the profile.
    alternatives shows what other strategies would have produced.
    fit_score indicates how well the budget matches the chosen strategy.
    """
    selected: BudgetAllocation
    alternatives: list[BudgetAllocation]        # Other strategies for comparison
    fit_score: float                            # [0.0, 1.0] — budget fit quality
    fit_label: str                              # "tight" | "comfortable" | "generous"
    daily_budget_estimate: Decimal              # per person per day (selected)
    suggestions: list[str]                      # Actionable improvement tips
