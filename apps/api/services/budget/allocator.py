"""
BudgetAllocator — computes deterministic budget allocations.

Responsibilities:
  1. Select the best-fit strategy from the profile's accommodation_style.
  2. Apply strategy weights to divide the total budget.
  3. Apply hard user constraints (min/max/fixed amounts per category).
  4. Protect the EMERGENCY reserve — it can only increase, never decrease below
     its strategy-defined minimum.
  5. Redistribute any slack caused by constraints proportionally across
     unconstrained categories.
  6. Guarantee the sum of all categories equals exactly total_budget
     (Decimal arithmetic, ROUND_HALF_UP on final penny correction).
  7. Compute fit_score: how well the budget matches the chosen strategy's tier.
  8. Support reallocation: accept a completed BudgetAllocation and a dict of
     overrides, re-run the pipeline, return a new BudgetAllocation.
  9. Validate an existing BudgetAllocation against current profile constraints.

Decimal-only: no float arithmetic in allocation math.

Algorithm:
  Phase 1: Apply fixed constraints → lock those category amounts.
  Phase 2: Distribute remaining budget by weight ratios across unlocked cats.
  Phase 3: Apply min/max clamps per category; collect excess/deficit.
  Phase 4: Redistribute excess/deficit across unconstrained categories.
  Phase 5: Penny-correct the largest category to make sum == total_budget.
  Phase 6: Build AllocationDetail objects with explanations.
"""

from __future__ import annotations

import structlog
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from services.budget.domain import (
    AllocationDetail,
    BudgetAllocation,
    BudgetCategory,
    BudgetConstraint,
    BudgetProfile,
    CATEGORY_LABELS,
)
from services.budget.strategies import STRATEGY_REGISTRY, get_strategy
from services.budget.strategies.base import BudgetStrategy

logger = structlog.get_logger(__name__)

_TWO_PLACES = Decimal("0.01")

# Mapping from accommodation_style to strategy name
_STYLE_TO_STRATEGY: dict[str, str] = {
    "hostel":     "backpacker",
    "budget":     "backpacker",
    "backpacker": "backpacker",
    "mid_range":  "mid_range",
    "midrange":   "mid_range",
    "boutique":   "mid_range",
    "luxury":     "luxury",
    "premium":    "luxury",
}

# Minimum absolute emergency reserve regardless of strategy
_MIN_EMERGENCY_ABSOLUTE: Decimal = Decimal("500")


def _quant(amount: Decimal) -> Decimal:
    """Round to 2 decimal places (ROUND_HALF_UP)."""
    return amount.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


class BudgetAllocator:
    """
    Computes, validates, and reallocates travel budgets.

    The allocator is stateless — each call to allocate(), validate(), or
    reallocate() creates and returns a new BudgetAllocation without side effects.

    Usage:
        allocator = BudgetAllocator()
        allocation = allocator.allocate(profile)
        score = allocator.calculate_fit_score(allocation)
    """

    # ---------------------------------------------------------------------------
    # Strategy selection
    # ---------------------------------------------------------------------------

    def select_strategy(self, profile: BudgetProfile) -> BudgetStrategy:
        """
        Choose the best-fit strategy for the profile.

        Maps accommodation_style to a strategy. Falls back to MidRangeStrategy
        for unknown styles so unknown inputs never raise errors.
        """
        style = profile.accommodation_style.lower().strip()
        strategy_name = _STYLE_TO_STRATEGY.get(style, "mid_range")
        return get_strategy(strategy_name)

    # ---------------------------------------------------------------------------
    # Core allocation
    # ---------------------------------------------------------------------------

    def allocate(
        self,
        profile: BudgetProfile,
        strategy: Optional[BudgetStrategy] = None,
    ) -> BudgetAllocation:
        """
        Compute a complete budget allocation for the given profile.

        Args:
            profile:  BudgetProfile with total_budget, days, travelers, style.
            strategy: Override the auto-selected strategy (for comparisons).

        Returns:
            BudgetAllocation with details for all 8 categories.
        """
        if strategy is None:
            strategy = self.select_strategy(profile)

        notes: list[str] = []
        total = profile.total_budget
        weights = strategy.weights

        # Phase 1: Identify fixed constraints and lock their amounts
        constraint_map: dict[BudgetCategory, BudgetConstraint] = {
            c.category: c for c in profile.constraints
        }
        fixed_amounts: dict[BudgetCategory, Decimal] = {}
        for cat, constraint in constraint_map.items():
            if constraint.fixed_amount is not None:
                fixed_amounts[cat] = _quant(constraint.fixed_amount)
                notes.append(
                    f"{CATEGORY_LABELS[cat]}: fixed at ₹{fixed_amounts[cat]:,.2f}"
                    + (f" ({constraint.reason})" if constraint.reason else "")
                )

        # Special handling: known transport cost
        if (
            profile.include_transport
            and profile.known_transport_cost is not None
            and BudgetCategory.TRANSPORT not in fixed_amounts
        ):
            fixed_amounts[BudgetCategory.TRANSPORT] = _quant(profile.known_transport_cost)
            notes.append(
                f"Transport: fixed at ₹{fixed_amounts[BudgetCategory.TRANSPORT]:,.2f} "
                "(pre-known cost)"
            )

        # Phase 2: Distribute remaining budget by weights
        fixed_total = sum(fixed_amounts.values()) if fixed_amounts else Decimal("0")
        remaining = total - fixed_total

        if remaining < Decimal("0"):
            # Fixed constraints exceed total budget — infeasible
            return self._infeasible(
                profile, strategy, fixed_amounts,
                f"Fixed constraints total ₹{fixed_total:,.0f} exceeds budget ₹{total:,.0f}.",
            )

        # Unlocked categories: apply weights to remaining budget
        unlocked_cats = [c for c in BudgetCategory if c not in fixed_amounts]
        unlocked_weight_total = sum(weights[c] for c in unlocked_cats)

        if unlocked_weight_total <= Decimal("0"):
            unlocked_weight_total = Decimal("1")  # Avoid division by zero

        raw_amounts: dict[BudgetCategory, Decimal] = dict(fixed_amounts)
        for cat in unlocked_cats:
            raw_amounts[cat] = _quant(
                remaining * (weights[cat] / unlocked_weight_total)
            )

        # Phase 3: Apply EMERGENCY floor
        emergency_floor = max(
            _MIN_EMERGENCY_ABSOLUTE,
            _quant(total * strategy.emergency_fraction),
        )
        if raw_amounts.get(BudgetCategory.EMERGENCY, Decimal("0")) < emergency_floor:
            shortage = emergency_floor - raw_amounts.get(BudgetCategory.EMERGENCY, Decimal("0"))
            raw_amounts[BudgetCategory.EMERGENCY] = emergency_floor
            notes.append(
                f"Emergency reserve raised to ₹{emergency_floor:,.2f} "
                f"(minimum floor applied; ₹{shortage:,.2f} redistributed from other categories)."
            )
            # Deduct shortage proportionally from other non-emergency, non-fixed categories
            adjustable = [
                c for c in unlocked_cats
                if c != BudgetCategory.EMERGENCY
            ]
            if adjustable:
                adj_total = sum(raw_amounts[c] for c in adjustable)
                if adj_total > Decimal("0"):
                    for cat in adjustable:
                        share = raw_amounts[cat] / adj_total
                        raw_amounts[cat] = _quant(
                            max(Decimal("0"), raw_amounts[cat] - shortage * share)
                        )

        # Phase 4: Apply min/max clamps
        excess = Decimal("0")
        for cat, constraint in constraint_map.items():
            if cat in fixed_amounts:
                continue
            cur = raw_amounts.get(cat, Decimal("0"))
            if constraint.min_amount is not None and cur < constraint.min_amount:
                excess -= (constraint.min_amount - cur)
                raw_amounts[cat] = constraint.min_amount
                notes.append(
                    f"{CATEGORY_LABELS[cat]}: raised to min ₹{constraint.min_amount:,.2f}"
                    + (f" ({constraint.reason})" if constraint.reason else "")
                )
            elif constraint.max_amount is not None and cur > constraint.max_amount:
                excess += (cur - constraint.max_amount)
                raw_amounts[cat] = constraint.max_amount
                notes.append(
                    f"{CATEGORY_LABELS[cat]}: capped at max ₹{constraint.max_amount:,.2f}"
                    + (f" ({constraint.reason})" if constraint.reason else "")
                )

        # Redistribute excess to unclamped, non-fixed, non-emergency categories
        if abs(excess) > Decimal("0.01"):
            redistributable = [
                c for c in unlocked_cats
                if c not in constraint_map
                and c != BudgetCategory.EMERGENCY
            ]
            if redistributable:
                redist_total = sum(raw_amounts[c] for c in redistributable)
                if redist_total > Decimal("0"):
                    for cat in redistributable:
                        share = raw_amounts[cat] / redist_total
                        raw_amounts[cat] = _quant(
                            max(Decimal("0"), raw_amounts[cat] + excess * share)
                        )

        # Phase 5: Penny correction — largest non-fixed category absorbs rounding
        computed_total = sum(raw_amounts.values()) if raw_amounts else Decimal("0")
        penny_diff = total - computed_total
        if penny_diff != Decimal("0"):
            # Find the largest adjustable (non-fixed, non-emergency) category
            adjustable_for_pennies = [
                c for c in BudgetCategory
                if c not in fixed_amounts and c != BudgetCategory.EMERGENCY
            ]
            if adjustable_for_pennies:
                largest_cat = max(adjustable_for_pennies, key=lambda c: raw_amounts.get(c, Decimal("0")))
                raw_amounts[largest_cat] = _quant(raw_amounts[largest_cat] + penny_diff)

        # Phase 6: Build AllocationDetail objects
        details = self._build_details(raw_amounts, profile, strategy)

        # Feasibility check
        feasible, feasibility_msg = self._check_feasibility(profile, strategy, details)

        logger.debug(
            "budget_allocated",
            strategy=strategy.name,
            total=str(total),
            feasible=feasible,
            notes=notes,
        )

        return BudgetAllocation(
            profile=profile,
            strategy_name=strategy.name,
            details=details,
            is_feasible=feasible,
            feasibility_message=feasibility_msg,
            allocation_notes=notes,
            total_allocated=sum((d.amount for d in details.values()), Decimal("0")),
        )

    # ---------------------------------------------------------------------------
    # Validation
    # ---------------------------------------------------------------------------

    def validate(self, allocation: BudgetAllocation) -> list[str]:
        """
        Validate an existing BudgetAllocation against its profile constraints.

        Returns:
            List of validation error messages. Empty list = valid.
        """
        errors: list[str] = []
        profile = allocation.profile
        total = profile.total_budget

        # 1. Sum check
        computed = sum((d.amount for d in allocation.details.values()), Decimal("0"))
        if abs(computed - total) > Decimal("0.05"):
            errors.append(
                f"Allocation total ₹{computed:,.2f} does not match budget ₹{total:,.2f}."
            )

        # 2. No negative amounts
        for cat, detail in allocation.details.items():
            if detail.amount < Decimal("0"):
                errors.append(
                    f"{CATEGORY_LABELS[cat]}: negative amount ₹{detail.amount:,.2f} is invalid."
                )

        # 3. Emergency reserve floor
        emergency_amount = allocation.details.get(
            BudgetCategory.EMERGENCY, AllocationDetail(
                BudgetCategory.EMERGENCY, Decimal("0"), Decimal("0"), None, ""
            )
        ).amount
        if emergency_amount < _MIN_EMERGENCY_ABSOLUTE:
            errors.append(
                f"Emergency reserve ₹{emergency_amount:,.2f} is below minimum "
                f"₹{_MIN_EMERGENCY_ABSOLUTE:,.2f}."
            )

        # 4. User constraints
        constraint_map = {c.category: c for c in profile.constraints}
        for cat, constraint in constraint_map.items():
            amt = allocation.details[cat].amount if cat in allocation.details else Decimal("0")
            if constraint.fixed_amount is not None:
                if abs(amt - constraint.fixed_amount) > Decimal("0.05"):
                    errors.append(
                        f"{CATEGORY_LABELS[cat]}: expected fixed ₹{constraint.fixed_amount:,.2f}, "
                        f"got ₹{amt:,.2f}."
                    )
            if constraint.min_amount is not None and amt < constraint.min_amount:
                errors.append(
                    f"{CATEGORY_LABELS[cat]}: ₹{amt:,.2f} is below minimum ₹{constraint.min_amount:,.2f}."
                )
            if constraint.max_amount is not None and amt > constraint.max_amount:
                errors.append(
                    f"{CATEGORY_LABELS[cat]}: ₹{amt:,.2f} exceeds maximum ₹{constraint.max_amount:,.2f}."
                )

        return errors

    # ---------------------------------------------------------------------------
    # Reallocation
    # ---------------------------------------------------------------------------

    def reallocate(
        self,
        allocation: BudgetAllocation,
        overrides: dict[BudgetCategory, Decimal],
    ) -> BudgetAllocation:
        """
        Recompute an allocation with category amount overrides.

        The overrides dict specifies explicit amounts for certain categories.
        These become new fixed constraints; the remaining budget is redistributed
        across unconstrained categories using the same strategy.

        Args:
            allocation: Original BudgetAllocation to rebase from.
            overrides:  Category → new amount (must not exceed total budget).

        Returns:
            New BudgetAllocation with overrides applied.
        """
        profile = allocation.profile
        strategy = get_strategy(allocation.strategy_name)

        # Convert overrides to BudgetConstraints and merge with existing constraints
        existing_constraints = {c.category: c for c in profile.constraints}
        new_constraints = []
        for cat, amount in overrides.items():
            if cat == BudgetCategory.EMERGENCY and amount < _MIN_EMERGENCY_ABSOLUTE:
                logger.warning(
                    "budget_reallocate_emergency_floor",
                    requested=str(amount),
                    floor=str(_MIN_EMERGENCY_ABSOLUTE),
                )
                amount = _MIN_EMERGENCY_ABSOLUTE
            new_constraints.append(
                BudgetConstraint(category=cat, fixed_amount=amount, reason="user override")
            )

        # Merge: overrides take precedence over existing constraints
        merged_constraints = list(existing_constraints.values())
        override_cats = {c.category for c in new_constraints}
        merged_constraints = [c for c in merged_constraints if c.category not in override_cats]
        merged_constraints.extend(new_constraints)

        new_profile = BudgetProfile(
            total_budget=profile.total_budget,
            num_days=profile.num_days,
            num_travelers=profile.num_travelers,
            accommodation_style=profile.accommodation_style,
            city=profile.city,
            include_transport=profile.include_transport,
            known_transport_cost=profile.known_transport_cost,
            constraints=merged_constraints,
            currency=profile.currency,
        )

        return self.allocate(new_profile, strategy=strategy)

    # ---------------------------------------------------------------------------
    # Daily budget estimate
    # ---------------------------------------------------------------------------

    def estimate_daily_budget(
        self,
        allocation: BudgetAllocation,
        category: Optional[BudgetCategory] = None,
    ) -> Decimal:
        """
        Estimate daily budget for a category (or total if category is None).

        For fixed costs (transport), daily_amount is computed over num_days.
        For daily costs (food, accommodation), daily_amount is already set.

        Returns per-person-per-day amount.
        """
        num_days = allocation.profile.num_days
        num_travelers = allocation.profile.num_travelers

        if category is None:
            total = allocation.profile.total_budget
            return _quant(total / Decimal(num_travelers) / Decimal(num_days))

        detail = allocation.details[category]
        if detail.daily_amount is not None:
            # daily_amount is already per-day for all travelers
            return _quant(detail.daily_amount / Decimal(num_travelers))
        # Amortize fixed cost over days
        return _quant(detail.amount / Decimal(num_days) / Decimal(num_travelers))

    # ---------------------------------------------------------------------------
    # Fit scoring
    # ---------------------------------------------------------------------------

    def calculate_fit_score(self, allocation: BudgetAllocation) -> float:
        """
        Score how well the budget fits the chosen strategy's expectations.

        Score [0.0, 1.0]:
          1.0 = budget is perfectly comfortable for the strategy tier
          0.7–0.9 = good fit with minor compromises
          0.5–0.7 = tight but workable
          0.3–0.5 = noticeably tight; consider downgrading strategy
          < 0.3 = budget is too small for this tier

        Calculation:
          Compares budget_per_person_per_day to the strategy's
          minimum_daily_budget_per_person and the "ideal" daily rate
          (2× the minimum). Uses a sigmoid-like normalization.
        """
        daily = float(allocation.profile.budget_per_person_per_day)
        strategy = get_strategy(allocation.strategy_name)
        floor = float(strategy.minimum_daily_budget_per_person)
        ideal = floor * 2.0

        if daily >= ideal:
            return 1.0
        if daily <= 0:
            return 0.0

        # Linear from 0.0 at floor*0.5 to 1.0 at ideal
        lower = floor * 0.5
        if daily <= lower:
            return 0.0

        score = (daily - lower) / (ideal - lower)
        return round(min(1.0, max(0.0, score)), 4)

    def fit_label(self, fit_score: float) -> str:
        """Human-readable label for a fit_score."""
        if fit_score >= 0.85:
            return "generous"
        if fit_score >= 0.60:
            return "comfortable"
        if fit_score >= 0.35:
            return "tight"
        return "very_tight"

    # ---------------------------------------------------------------------------
    # Private helpers
    # ---------------------------------------------------------------------------

    def _build_details(
        self,
        amounts: dict[BudgetCategory, Decimal],
        profile: BudgetProfile,
        strategy: BudgetStrategy,
    ) -> dict[BudgetCategory, AllocationDetail]:
        """Build AllocationDetail for each category."""
        total = profile.total_budget
        num_days = Decimal(profile.num_days)
        details: dict[BudgetCategory, AllocationDetail] = {}

        # Fixed/daily classification
        _fixed_cats = {BudgetCategory.TRANSPORT}   # amortized over trip, not per-day
        _daily_cats = {
            BudgetCategory.ACCOMMODATION,
            BudgetCategory.FOOD,
            BudgetCategory.LOCAL_TRAVEL,
            BudgetCategory.ACTIVITIES,
            BudgetCategory.SHOPPING,
            BudgetCategory.MISC,
        }

        for cat in BudgetCategory:
            amount = amounts.get(cat, Decimal("0"))
            fraction = _quant(amount / total) if total > Decimal("0") else Decimal("0")

            if cat in _fixed_cats:
                daily_amount = None  # Transport is a one-time cost; no daily split
            else:
                daily_amount = _quant(amount / num_days)

            reason = self._build_reason(cat, amount, fraction, strategy, profile)
            details[cat] = AllocationDetail(
                category=cat,
                amount=amount,
                fraction=fraction,
                daily_amount=daily_amount,
                reason=reason,
            )

        return details

    def _build_reason(
        self,
        cat: BudgetCategory,
        amount: Decimal,
        fraction: Decimal,
        strategy: BudgetStrategy,
        profile: BudgetProfile,
    ) -> str:
        """Build a human-readable explanation for a category's allocation."""
        label = CATEGORY_LABELS[cat]
        pct = float(fraction) * 100
        num_days = profile.num_days
        num_travelers = profile.num_travelers

        per_person = _quant(amount / Decimal(num_travelers))

        if cat == BudgetCategory.EMERGENCY:
            return (
                f"₹{amount:,.0f} ({pct:.0f}% of budget) reserved for emergencies. "
                "Protected — not accessible for planned expenses."
            )
        if cat == BudgetCategory.TRANSPORT:
            return (
                f"₹{amount:,.0f} ({pct:.0f}% of budget) for inter-city transport. "
                f"₹{per_person:,.0f} per person for the full trip."
            )
        if cat == BudgetCategory.ACCOMMODATION:
            per_night = _quant(amount / Decimal(num_days))
            return (
                f"₹{amount:,.0f} ({pct:.0f}% of budget) for {num_days} nights. "
                f"₹{per_night:,.0f}/night total ({strategy.name} tier)."
            )
        if cat == BudgetCategory.FOOD:
            per_day = _quant(amount / Decimal(num_days))
            return (
                f"₹{amount:,.0f} ({pct:.0f}% of budget) for {num_days} days of meals. "
                f"₹{per_day:,.0f}/day for all {num_travelers} traveler(s)."
            )

        daily = _quant(amount / Decimal(num_days))
        return (
            f"₹{amount:,.0f} ({pct:.0f}% of budget) for {label.lower()} "
            f"over {num_days} days. ₹{daily:,.0f}/day."
        )

    def _check_feasibility(
        self,
        profile: BudgetProfile,
        strategy: BudgetStrategy,
        details: dict[BudgetCategory, AllocationDetail],
    ) -> tuple[bool, Optional[str]]:
        """Check if the allocation is viable for the chosen strategy tier."""
        daily = profile.budget_per_person_per_day
        floor = strategy.minimum_daily_budget_per_person

        if daily < floor:
            msg = (
                f"Budget provides only ₹{daily:,.0f}/person/day, below the "
                f"{strategy.name} tier minimum of ₹{floor:,.0f}. "
                f"Consider using the backpacker tier (min ₹700/person/day) "
                f"or increasing your budget."
            )
            return False, msg

        # Check accommodation is non-trivial
        accomm = details.get(BudgetCategory.ACCOMMODATION)
        if accomm and profile.num_days > 0:
            per_night = _quant(accomm.amount / Decimal(profile.num_days))
            if per_night < Decimal("200"):
                return False, (
                    f"Accommodation budget of ₹{per_night:,.0f}/night is too low "
                    "to secure even basic lodging."
                )

        return True, None

    def _infeasible(
        self,
        profile: BudgetProfile,
        strategy: BudgetStrategy,
        fixed_amounts: dict[BudgetCategory, Decimal],
        message: str,
    ) -> BudgetAllocation:
        """Build a zero-allocation BudgetAllocation for infeasible scenarios."""
        details: dict[BudgetCategory, AllocationDetail] = {}
        total = profile.total_budget
        for cat in BudgetCategory:
            amt = fixed_amounts.get(cat, Decimal("0"))
            fraction = _quant(amt / total) if total > Decimal("0") else Decimal("0")
            details[cat] = AllocationDetail(
                category=cat,
                amount=amt,
                fraction=fraction,
                daily_amount=None,
                reason="Infeasible — constraints exceed total budget.",
            )
        return BudgetAllocation(
            profile=profile,
            strategy_name=strategy.name,
            details=details,
            is_feasible=False,
            feasibility_message=message,
            allocation_notes=[message],
            total_allocated=sum(fixed_amounts.values()) if fixed_amounts else Decimal("0"),
        )
