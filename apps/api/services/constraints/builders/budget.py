"""
BudgetConstraintBuilder — Phase 5C.

Derives a BudgetConstraint from a BudgetAllocation (Phase 5B output).

Responsibilities:
  - Map all 8 BudgetCategory amounts to named constraint fields.
  - Emit a BLOCKER if the allocation is infeasible.
  - Emit a WARNING if the fit_score is very tight (< 0.35 threshold).
  - Emit an ERROR if the emergency reserve is below the absolute minimum.
  - Emit an INFO if any daily budget category is zero (may limit options).

The builder is stateless. Call build() to obtain the constraint + any violations.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from services.budget.domain import BudgetAllocation, BudgetCategory
from services.constraints.domain import (
    BudgetConstraint,
    ConstraintSeverity,
    ConstraintViolation,
)

# Must match _MIN_EMERGENCY_ABSOLUTE in allocator.py
_MIN_EMERGENCY_ABSOLUTE: Decimal = Decimal("500")

# Fit score below which we emit a WARNING (budget is very tight)
_TIGHT_FIT_THRESHOLD: float = 0.35


class BudgetConstraintBuilder:
    """
    Builds a BudgetConstraint from a BudgetAllocation.

    Usage:
        builder = BudgetConstraintBuilder()
        constraint, violations = builder.build(allocation)
    """

    def build(
        self,
        allocation: BudgetAllocation,
        fit_score: Optional[float] = None,
    ) -> tuple[BudgetConstraint, list[ConstraintViolation]]:
        """
        Build constraint + collect violations.

        Args:
            allocation: Output of BudgetAllocator.allocate().
            fit_score:  Optional score from BudgetAllocator.calculate_fit_score().
                        If provided, used to emit tightness warnings.

        Returns:
            (BudgetConstraint, list[ConstraintViolation])
        """
        violations: list[ConstraintViolation] = []

        # ------------------------------------------------------------------
        # Extract amounts from allocation details
        # ------------------------------------------------------------------
        transport_budget = allocation.amount(BudgetCategory.TRANSPORT)
        food_daily = allocation.details[BudgetCategory.FOOD].daily_amount
        activities_daily = allocation.details[BudgetCategory.ACTIVITIES].daily_amount
        local_travel_daily = allocation.details[BudgetCategory.LOCAL_TRAVEL].daily_amount
        shopping_budget = allocation.amount(BudgetCategory.SHOPPING)
        emergency_reserve = allocation.emergency_reserve
        misc_budget = allocation.amount(BudgetCategory.MISC)

        # Accommodation daily — may be None for fixed costs
        accommodation_daily = allocation.details[BudgetCategory.ACCOMMODATION].daily_amount

        # ------------------------------------------------------------------
        # Violation checks
        # ------------------------------------------------------------------

        # BLOCKER: infeasible allocation (constraints exceed budget)
        if not allocation.is_feasible:
            msg = allocation.feasibility_message or (
                "Budget allocation is infeasible — total constraints exceed the total budget."
            )
            violations.append(ConstraintViolation(
                constraint_type="BudgetConstraint",
                field="total_budget",
                message=msg,
                severity=ConstraintSeverity.BLOCKER,
                value=str(allocation.profile.total_budget),
            ))

        # ERROR: emergency reserve below absolute minimum
        if emergency_reserve < _MIN_EMERGENCY_ABSOLUTE:
            violations.append(ConstraintViolation(
                constraint_type="BudgetConstraint",
                field="emergency_reserve",
                message=(
                    f"Emergency reserve ₹{emergency_reserve:,.2f} is below the "
                    f"required minimum of ₹{_MIN_EMERGENCY_ABSOLUTE:,.2f}."
                ),
                severity=ConstraintSeverity.ERROR,
                value=str(emergency_reserve),
                expected=str(_MIN_EMERGENCY_ABSOLUTE),
            ))

        # ERROR: transport budget is negative (should never happen, guard anyway)
        if transport_budget < Decimal("0"):
            violations.append(ConstraintViolation(
                constraint_type="BudgetConstraint",
                field="transport_budget",
                message=f"Transport budget is negative: ₹{transport_budget:,.2f}.",
                severity=ConstraintSeverity.ERROR,
                value=str(transport_budget),
                expected=">= 0",
            ))

        # WARNING: fit score is very tight
        if fit_score is not None and fit_score < _TIGHT_FIT_THRESHOLD:
            violations.append(ConstraintViolation(
                constraint_type="BudgetConstraint",
                field="fit_score",
                message=(
                    f"Budget fit score is {fit_score:.2f} — very tight for "
                    "the chosen accommodation style. "
                    "Consider reducing trip duration or switching to backpacker tier."
                ),
                severity=ConstraintSeverity.WARNING,
                value=round(fit_score, 2),
                expected=f">= {_TIGHT_FIT_THRESHOLD}",
            ))

        # INFO: zero daily food budget limits restaurant options
        if food_daily is not None and food_daily <= Decimal("0"):
            violations.append(ConstraintViolation(
                constraint_type="BudgetConstraint",
                field="food_daily",
                message="Daily food budget is ₹0 — restaurant options will be severely limited.",
                severity=ConstraintSeverity.INFO,
                value=str(food_daily),
            ))

        # INFO: zero daily activities budget
        if activities_daily is not None and activities_daily <= Decimal("0"):
            violations.append(ConstraintViolation(
                constraint_type="BudgetConstraint",
                field="activities_daily",
                message="Daily activities budget is ₹0 — paid attractions cannot be included.",
                severity=ConstraintSeverity.INFO,
                value=str(activities_daily),
            ))

        # ------------------------------------------------------------------
        # Build the constraint
        # ------------------------------------------------------------------
        constraint = BudgetConstraint(
            total_budget=allocation.profile.total_budget,
            transport_budget=transport_budget,
            accommodation_daily=accommodation_daily,
            food_daily=food_daily,
            activities_daily=activities_daily,
            local_travel_daily=local_travel_daily,
            shopping_budget=shopping_budget,
            emergency_reserve=emergency_reserve,
            misc_budget=misc_budget,
            currency=allocation.profile.currency,
        )

        return constraint, violations
