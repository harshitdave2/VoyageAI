"""
BudgetService — orchestrates budget allocation, validation, and recommendations.

Responsibilities:
  - create_allocation: Build allocation from a BudgetProfile.
  - validate_allocation: Check an existing allocation for constraint violations.
  - reallocate: Apply overrides and recompute.
  - estimate_daily_budget: Per-person-per-day cost for any category.
  - get_recommendation: Build a BudgetRecommendation with suggestions.
  - compare_strategies: Allocate using all three strategies for comparison.

The service is stateless — no database dependencies in Phase 5B.
It is compatible with the future itinerary engine (Phase 5C+):
  - BudgetAllocation.details is keyed by BudgetCategory enum.
  - AllocationDetail.daily_amount is always populated for daily categories.
  - BudgetRecommendation.selected gives the best allocation directly.
"""

from __future__ import annotations

import structlog
from decimal import Decimal
from typing import Optional

from services.budget.allocator import BudgetAllocator
from services.budget.domain import (
    BudgetAllocation,
    BudgetCategory,
    BudgetProfile,
    BudgetRecommendation,
)
from services.budget.strategies import STRATEGY_REGISTRY, get_strategy

logger = structlog.get_logger(__name__)

# Ordered for comparison display: cheapest → most expensive
_STRATEGY_ORDER = ["backpacker", "mid_range", "luxury"]


class BudgetService:
    """
    High-level budget operations for the API layer.

    Usage:
        service = BudgetService()
        recommendation = service.get_recommendation(profile)
        allocation = service.create_allocation(profile)
        errors = service.validate_allocation(allocation)
    """

    def __init__(self, allocator: Optional[BudgetAllocator] = None) -> None:
        self._allocator = allocator or BudgetAllocator()

    # ---------------------------------------------------------------------------
    # Core operations
    # ---------------------------------------------------------------------------

    def create_allocation(self, profile: BudgetProfile) -> BudgetAllocation:
        """
        Create a budget allocation for the profile using the best-fit strategy.

        Returns:
            BudgetAllocation with all 8 categories populated.
        """
        allocation = self._allocator.allocate(profile)
        logger.info(
            "budget_allocation_created",
            strategy=allocation.strategy_name,
            total=str(profile.total_budget),
            feasible=allocation.is_feasible,
            city=profile.city,
        )
        return allocation

    def validate_allocation(self, allocation: BudgetAllocation) -> list[str]:
        """
        Validate an existing allocation.

        Returns:
            List of error messages. Empty = valid.
        """
        errors = self._allocator.validate(allocation)
        logger.debug(
            "budget_validation",
            errors=len(errors),
            feasible=len(errors) == 0,
        )
        return errors

    def reallocate(
        self,
        allocation: BudgetAllocation,
        overrides: dict[BudgetCategory, Decimal],
    ) -> BudgetAllocation:
        """
        Reallocate budget with category amount overrides.

        The EMERGENCY category is protected — if you pass a lower amount,
        the floor is enforced silently.

        Returns:
            New BudgetAllocation with overrides applied and budget rebalanced.
        """
        new_allocation = self._allocator.reallocate(allocation, overrides)
        logger.info(
            "budget_reallocated",
            strategy=new_allocation.strategy_name,
            override_categories=list(overrides.keys()),
            feasible=new_allocation.is_feasible,
        )
        return new_allocation

    def estimate_daily_budget(
        self,
        profile: BudgetProfile,
        category: Optional[BudgetCategory] = None,
    ) -> Decimal:
        """
        Estimate per-person-per-day budget for a category (or total).

        Does a full allocation internally, then reads the daily amount.
        Suitable for quick estimates without needing a full allocation response.
        """
        allocation = self._allocator.allocate(profile)
        return self._allocator.estimate_daily_budget(allocation, category)

    # ---------------------------------------------------------------------------
    # Recommendation
    # ---------------------------------------------------------------------------

    def get_recommendation(self, profile: BudgetProfile) -> BudgetRecommendation:
        """
        Build a BudgetRecommendation with the best allocation + alternatives.

        Allocates using all three strategies. The best-fit strategy (matching
        accommodation_style) becomes selected. The others become alternatives.

        Also computes a fit_score and actionable suggestions.

        Returns:
            BudgetRecommendation
        """
        # Allocate with all strategies
        all_allocations: dict[str, BudgetAllocation] = {}
        for name in _STRATEGY_ORDER:
            strategy = get_strategy(name)
            all_allocations[name] = self._allocator.allocate(profile, strategy=strategy)

        # Select best-fit
        best_strategy = self._allocator.select_strategy(profile)
        selected = all_allocations[best_strategy.name]

        # Alternatives
        alternatives = [
            v for k, v in all_allocations.items()
            if k != best_strategy.name
        ]

        fit_score = self._allocator.calculate_fit_score(selected)
        label = self._allocator.fit_label(fit_score)
        daily = self._allocator.estimate_daily_budget(selected)
        suggestions = self._build_suggestions(selected, fit_score, alternatives, all_allocations)

        logger.info(
            "budget_recommendation_built",
            strategy=best_strategy.name,
            fit_score=fit_score,
            fit_label=label,
            daily_per_person=str(daily),
        )

        return BudgetRecommendation(
            selected=selected,
            alternatives=alternatives,
            fit_score=fit_score,
            fit_label=label,
            daily_budget_estimate=daily,
            suggestions=suggestions,
        )

    def compare_strategies(self, profile: BudgetProfile) -> dict[str, BudgetAllocation]:
        """
        Return allocations for all three strategies (useful for side-by-side display).

        Returns:
            dict[strategy_name, BudgetAllocation] for all strategies.
        """
        return {
            name: self._allocator.allocate(profile, strategy=get_strategy(name))
            for name in _STRATEGY_ORDER
        }

    # ---------------------------------------------------------------------------
    # Private helpers
    # ---------------------------------------------------------------------------

    def _build_suggestions(
        self,
        selected: BudgetAllocation,
        fit_score: float,
        alternatives: list[BudgetAllocation],
        all_allocations: dict[str, BudgetAllocation],
    ) -> list[str]:
        """Generate actionable budget suggestions."""
        suggestions: list[str] = []
        profile = selected.profile

        # Tight budget suggestions
        if fit_score < 0.50:
            backpacker_alloc = all_allocations.get("backpacker")
            if backpacker_alloc and backpacker_alloc.is_feasible:
                daily_bp = self._allocator.estimate_daily_budget(backpacker_alloc)
                suggestions.append(
                    f"Switching to backpacker tier would give you ₹{daily_bp:,.0f}/person/day — "
                    "a more comfortable margin for this budget."
                )

        if fit_score < 0.35:
            suggestions.append(
                "Your budget is very tight for this accommodation style. "
                "Consider reducing trip duration by 1–2 days to free up daily spend."
            )

        # Emergency reserve check
        emergency_amt = selected.emergency_reserve
        emergency_pct = float(selected.details[BudgetCategory.EMERGENCY].fraction) * 100
        if emergency_pct < 5:
            suggestions.append(
                f"Emergency reserve is ₹{emergency_amt:,.0f} ({emergency_pct:.1f}%). "
                "We recommend at least 5% for unexpected expenses."
            )

        # Generous budget suggestions
        if fit_score >= 0.90:
            suggestions.append(
                "Your budget is very comfortable. Consider upgrading to premium "
                "experiences or extending your trip by 1–2 days."
            )

        # Transport tip
        transport_pct = float(selected.details[BudgetCategory.TRANSPORT].fraction) * 100
        if transport_pct > 35:
            suggestions.append(
                f"Transport takes {transport_pct:.0f}% of your budget. "
                "Consider flexible dates or trains instead of flights to save ₹1,000–₹5,000."
            )

        # Food tip for luxury
        if selected.strategy_name == "luxury":
            food_daily = selected.daily_amount(BudgetCategory.FOOD)
            if food_daily:
                per_person = food_daily / Decimal(profile.num_travelers)
                if per_person < Decimal("1000"):
                    suggestions.append(
                        "Food budget is on the lower end for a luxury trip. "
                        "Consider allocating more for fine dining experiences."
                    )

        return suggestions
