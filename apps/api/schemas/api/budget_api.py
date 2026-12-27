"""
Budget API schemas — request and response Pydantic models for Phase 5B.

Endpoints:
  POST /budget/allocate    → BudgetAllocateRequest  → BudgetAllocateResponse
  POST /budget/reallocate  → BudgetReallocateRequest → BudgetAllocateResponse
  POST /budget/validate    → BudgetValidateRequest  → BudgetValidateResponse
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from pydantic import Field, field_validator, model_validator

from schemas.base import APIBaseModel


# ---------------------------------------------------------------------------
# Shared enums (string-typed for JSON compatibility)
# ---------------------------------------------------------------------------

VALID_CATEGORIES = {
    "accommodation", "transport", "food", "activities",
    "local_travel", "shopping", "emergency", "misc",
}

VALID_STYLES = {"hostel", "budget", "backpacker", "mid_range", "boutique", "luxury", "premium"}

VALID_STRATEGIES = {"backpacker", "mid_range", "luxury"}


# ---------------------------------------------------------------------------
# Request: constraint item
# ---------------------------------------------------------------------------

class BudgetConstraintItem(APIBaseModel):
    """
    A hard constraint on a single budget category.

    At most one of fixed_amount, min_amount, max_amount should be set.
    fixed_amount takes precedence if provided alongside others.
    """
    category: str = Field(description="Budget category name", examples=["transport"])
    fixed_amount: Optional[Decimal] = Field(
        default=None, gt=0, description="Exact INR amount to allocate"
    )
    min_amount: Optional[Decimal] = Field(
        default=None, gt=0, description="Minimum INR amount"
    )
    max_amount: Optional[Decimal] = Field(
        default=None, gt=0, description="Maximum INR amount"
    )
    reason: str = Field(default="", description="Why this constraint was set")

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        v = v.lower().strip()
        if v not in VALID_CATEGORIES:
            raise ValueError(f"'{v}' is not a valid category. Valid: {sorted(VALID_CATEGORIES)}")
        return v


# ---------------------------------------------------------------------------
# Request: allocation
# ---------------------------------------------------------------------------

class BudgetAllocateRequest(APIBaseModel):
    """
    Request body for POST /budget/allocate.

    Provide total_budget and trip parameters. The system selects the best
    strategy based on accommodation_style and returns a full allocation.
    """
    total_budget: Decimal = Field(
        gt=0,
        description="Total trip budget in INR (all travelers, all categories)",
        examples=[50000],
    )
    num_days: int = Field(
        ge=1, le=30,
        description="Trip duration in days",
        examples=[5],
    )
    num_travelers: int = Field(
        ge=1, le=12,
        description="Number of travelers",
        examples=[2],
    )
    accommodation_style: str = Field(
        default="mid_range",
        description="Accommodation tier: hostel/backpacker/budget/mid_range/boutique/luxury/premium",
        examples=["mid_range"],
    )
    city: str = Field(
        default="",
        description="Destination city (for context only)",
        examples=["Goa"],
    )
    include_transport: bool = Field(
        default=True,
        description="Whether inter-city transport is included in this budget",
    )
    known_transport_cost: Optional[Decimal] = Field(
        default=None,
        gt=0,
        description="Pre-known total transport cost (overrides strategy estimate)",
    )
    constraints: list[BudgetConstraintItem] = Field(
        default_factory=list,
        description="Hard constraints on specific categories",
    )
    currency: str = Field(
        default="INR",
        min_length=3,
        max_length=3,
        description="ISO 4217 currency code",
    )

    @field_validator("accommodation_style")
    @classmethod
    def validate_style(cls, v: str) -> str:
        v = v.lower().strip()
        if v not in VALID_STYLES:
            raise ValueError(
                f"'{v}' is not a valid accommodation style. "
                f"Valid options: {sorted(VALID_STYLES)}"
            )
        return v


# ---------------------------------------------------------------------------
# Request: reallocate
# ---------------------------------------------------------------------------

class BudgetReallocateRequest(APIBaseModel):
    """
    Request body for POST /budget/reallocate.

    Provide the original allocation parameters (identical to allocate)
    plus overrides: a mapping of category → new exact amount.

    The service will lock the overridden categories and redistribute
    the remaining budget across all unconstrained categories.

    Note: EMERGENCY reserve cannot be set below ₹500.
    """
    # Include everything from BudgetAllocateRequest
    total_budget: Decimal = Field(gt=0, examples=[50000])
    num_days: int = Field(ge=1, le=30, examples=[5])
    num_travelers: int = Field(ge=1, le=12, examples=[2])
    accommodation_style: str = Field(default="mid_range")
    city: str = Field(default="")
    include_transport: bool = Field(default=True)
    known_transport_cost: Optional[Decimal] = Field(default=None, gt=0)
    constraints: list[BudgetConstraintItem] = Field(default_factory=list)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    # Original strategy used (so reallocate respects same tier)
    strategy: str = Field(
        default="mid_range",
        description="Strategy name used for the original allocation",
        examples=["mid_range"],
    )
    # The overrides
    overrides: dict[str, Decimal] = Field(
        description="Category name → new exact INR amount",
        examples=[{"transport": 12000, "accommodation": 20000}],
    )

    @field_validator("accommodation_style", "strategy")
    @classmethod
    def validate_style_and_strategy(cls, v: str) -> str:
        v = v.lower().strip()
        valid = VALID_STYLES | VALID_STRATEGIES
        if v not in valid:
            raise ValueError(f"'{v}' is not valid. Valid options: {sorted(valid)}")
        return v

    @field_validator("overrides")
    @classmethod
    def validate_overrides(cls, v: dict[str, Decimal]) -> dict[str, Decimal]:
        normalized: dict[str, Decimal] = {}
        for cat, amount in v.items():
            cat_lower = cat.lower().strip()
            if cat_lower not in VALID_CATEGORIES:
                raise ValueError(f"'{cat}' is not a valid category.")
            if amount <= 0:
                raise ValueError(f"Override amount for '{cat}' must be > 0.")
            normalized[cat_lower] = amount
        return normalized

    @model_validator(mode="after")
    def validate_overrides_sum(self) -> "BudgetReallocateRequest":
        total_overrides = sum(self.overrides.values(), Decimal("0"))
        if total_overrides > self.total_budget:
            raise ValueError(
                f"Override amounts total ₹{total_overrides:,.2f} exceeds "
                f"total budget ₹{self.total_budget:,.2f}."
            )
        return self


# ---------------------------------------------------------------------------
# Request: validate
# ---------------------------------------------------------------------------

class BudgetValidateRequest(APIBaseModel):
    """
    Request body for POST /budget/validate.

    Provide an allocation (category → amount dict) and the original profile
    parameters. The service validates the allocation against the profile
    constraints and feasibility rules.
    """
    total_budget: Decimal = Field(gt=0, examples=[50000])
    num_days: int = Field(ge=1, le=30, examples=[5])
    num_travelers: int = Field(ge=1, le=12, examples=[2])
    accommodation_style: str = Field(default="mid_range")
    constraints: list[BudgetConstraintItem] = Field(default_factory=list)
    allocation: dict[str, Decimal] = Field(
        description="Category name → allocated INR amount",
        examples=[{
            "accommodation": 18000,
            "transport": 10000,
            "food": 8000,
            "activities": 5000,
            "local_travel": 3000,
            "shopping": 2000,
            "emergency": 2500,
            "misc": 1500,
        }],
    )

    @field_validator("allocation")
    @classmethod
    def validate_allocation_categories(cls, v: dict[str, Decimal]) -> dict[str, Decimal]:
        normalized: dict[str, Decimal] = {}
        for cat, amount in v.items():
            cat_lower = cat.lower().strip()
            if cat_lower not in VALID_CATEGORIES:
                raise ValueError(f"'{cat}' is not a valid category.")
            normalized[cat_lower] = amount
        return normalized


# ---------------------------------------------------------------------------
# Response: allocation detail item
# ---------------------------------------------------------------------------

class AllocationDetailItem(APIBaseModel):
    """Serialized AllocationDetail for API responses."""
    category: str
    amount: Decimal
    fraction: Decimal
    daily_amount: Optional[Decimal] = None
    reason: str


# ---------------------------------------------------------------------------
# Response: budget allocation
# ---------------------------------------------------------------------------

class BudgetAllocateResponse(APIBaseModel):
    """
    Response for POST /budget/allocate and POST /budget/reallocate.

    Mirrors BudgetAllocation structure for API consumers.
    """
    strategy_name: str = Field(description="Strategy used: backpacker | mid_range | luxury")
    total_budget: Decimal
    currency: str
    num_days: int
    num_travelers: int
    is_feasible: bool
    feasibility_message: Optional[str] = None
    details: list[AllocationDetailItem] = Field(
        description="Per-category allocation, ordered by BudgetCategory definition order"
    )
    allocation_notes: list[str] = Field(
        description="Explanations for non-default allocation decisions"
    )
    total_allocated: Decimal
    daily_per_person: Decimal = Field(
        description="Total budget per person per day (gross)"
    )
    fit_score: float = Field(
        ge=0.0, le=1.0,
        description="How well the budget fits the chosen strategy tier [0,1]"
    )
    fit_label: str = Field(
        description="Human-readable fit quality: very_tight | tight | comfortable | generous"
    )


# ---------------------------------------------------------------------------
# Response: validation
# ---------------------------------------------------------------------------

class BudgetValidateResponse(APIBaseModel):
    """Response for POST /budget/validate."""
    is_valid: bool
    errors: list[str] = Field(
        description="Validation error messages. Empty list = valid."
    )
    total_budget: Decimal
    total_allocated: Decimal
    unallocated: Decimal = Field(
        description="Budget not yet allocated (total_budget − total_allocated). "
                    "Should be 0 for a complete allocation."
    )


# ---------------------------------------------------------------------------
# Response: recommendation (full)
# ---------------------------------------------------------------------------

class StrategyComparisonItem(APIBaseModel):
    """One strategy's allocation summary for side-by-side display."""
    strategy_name: str
    is_feasible: bool
    daily_per_person: Decimal
    accommodation_per_night: Decimal
    food_per_day: Decimal
    fit_score: float
    fit_label: str


class BudgetRecommendationResponse(APIBaseModel):
    """
    Extended response for GET /budget/recommend (optional future endpoint).
    Not exposed in Phase 5B endpoints — embedded in BudgetAllocateResponse.
    """
    selected: BudgetAllocateResponse
    alternatives: list[BudgetAllocateResponse]
    fit_score: float
    fit_label: str
    daily_budget_estimate: Decimal
    suggestions: list[str]
    strategy_comparison: list[StrategyComparisonItem]
