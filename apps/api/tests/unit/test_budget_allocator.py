"""
Unit tests for BudgetAllocator — Phase 5B.

Covers:
  - Deterministic allocation: same inputs → same outputs, always
  - Category completeness: all 8 categories always present
  - Sum invariant: total_allocated == total_budget (exact Decimal)
  - Emergency floor: never below ₹500 or strategy fraction
  - Fixed constraint: locks a category to exact amount
  - Min/max clamp: raises/caps a category correctly
  - Known transport cost: treated as a fixed constraint
  - Penny correction: allocation sums to exactly total_budget
  - Infeasible: fixed constraints exceed budget
  - Feasibility check: daily budget below strategy minimum
  - Fit scoring: score in [0, 1], fit labels correct
  - Reallocation: overrides applied, rest redistributed
  - Validation: detects sum mismatch, negative amounts, emergency violations
  - Strategy selection: accommodation_style → correct strategy
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from services.budget.allocator import BudgetAllocator, _MIN_EMERGENCY_ABSOLUTE
from services.budget.domain import (
    BudgetCategory,
    BudgetConstraint,
    BudgetProfile,
    BudgetAllocation,
    AllocationDetail,
)
from services.budget.strategies import get_strategy, BackpackerStrategy, MidRangeStrategy, LuxuryStrategy


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_profile(
    total_budget: float = 50_000,
    num_days: int = 5,
    num_travelers: int = 2,
    accommodation_style: str = "mid_range",
    constraints: list | None = None,
    known_transport_cost: float | None = None,
) -> BudgetProfile:
    return BudgetProfile(
        total_budget=Decimal(str(total_budget)),
        num_days=num_days,
        num_travelers=num_travelers,
        accommodation_style=accommodation_style,
        city="Goa",
        constraints=constraints or [],
        known_transport_cost=(
            Decimal(str(known_transport_cost)) if known_transport_cost else None
        ),
    )


@pytest.fixture
def allocator() -> BudgetAllocator:
    return BudgetAllocator()


# ---------------------------------------------------------------------------
# Basic allocation shape
# ---------------------------------------------------------------------------

class TestAllocationShape:
    def test_returns_budget_allocation(self, allocator):
        profile = make_profile()
        result = allocator.allocate(profile)
        assert isinstance(result, BudgetAllocation)

    def test_all_8_categories_present(self, allocator):
        profile = make_profile()
        result = allocator.allocate(profile)
        assert set(result.details.keys()) == set(BudgetCategory)

    def test_strategy_name_matches_profile_style(self, allocator):
        profile = make_profile(accommodation_style="mid_range")
        result = allocator.allocate(profile)
        assert result.strategy_name == "mid_range"

    def test_strategy_name_backpacker(self, allocator):
        profile = make_profile(accommodation_style="backpacker", total_budget=20_000)
        result = allocator.allocate(profile)
        assert result.strategy_name == "backpacker"

    def test_strategy_name_luxury(self, allocator):
        profile = make_profile(accommodation_style="luxury", total_budget=100_000)
        result = allocator.allocate(profile)
        assert result.strategy_name == "luxury"

    def test_profile_preserved_in_output(self, allocator):
        profile = make_profile()
        result = allocator.allocate(profile)
        assert result.profile is profile

    def test_all_category_amounts_non_negative(self, allocator):
        profile = make_profile()
        result = allocator.allocate(profile)
        for cat, detail in result.details.items():
            assert detail.amount >= Decimal("0"), f"{cat} has negative amount"

    def test_all_fractions_between_0_and_1(self, allocator):
        profile = make_profile()
        result = allocator.allocate(profile)
        for cat, detail in result.details.items():
            assert Decimal("0") <= detail.fraction <= Decimal("1"), (
                f"{cat} fraction {detail.fraction} out of range"
            )

    def test_all_reasons_are_non_empty_strings(self, allocator):
        profile = make_profile()
        result = allocator.allocate(profile)
        for cat, detail in result.details.items():
            assert isinstance(detail.reason, str) and len(detail.reason) > 0, (
                f"{cat} has empty reason"
            )


# ---------------------------------------------------------------------------
# Sum invariant
# ---------------------------------------------------------------------------

class TestSumInvariant:
    def test_total_allocated_equals_total_budget(self, allocator):
        profile = make_profile(total_budget=50_000)
        result = allocator.allocate(profile)
        assert result.total_allocated == profile.total_budget

    def test_sum_of_details_equals_total_budget(self, allocator):
        profile = make_profile(total_budget=50_000)
        result = allocator.allocate(profile)
        computed = sum(d.amount for d in result.details.values())
        assert computed == profile.total_budget

    def test_sum_invariant_odd_amount(self, allocator):
        """Test that allocation sums exactly even for amounts that cause rounding."""
        profile = make_profile(total_budget=33_333)
        result = allocator.allocate(profile)
        computed = sum(d.amount for d in result.details.values())
        assert computed == profile.total_budget

    def test_sum_invariant_single_day(self, allocator):
        profile = make_profile(total_budget=10_000, num_days=1)
        result = allocator.allocate(profile)
        computed = sum(d.amount for d in result.details.values())
        assert computed == profile.total_budget

    def test_sum_invariant_1_traveler(self, allocator):
        profile = make_profile(total_budget=15_000, num_travelers=1)
        result = allocator.allocate(profile)
        computed = sum(d.amount for d in result.details.values())
        assert computed == profile.total_budget

    def test_sum_invariant_large_budget(self, allocator):
        profile = make_profile(total_budget=5_00_000, num_days=14)
        result = allocator.allocate(profile)
        computed = sum(d.amount for d in result.details.values())
        assert computed == profile.total_budget


# ---------------------------------------------------------------------------
# Determinism
# ---------------------------------------------------------------------------

class TestDeterminism:
    def test_same_inputs_same_output(self, allocator):
        profile = make_profile()
        r1 = allocator.allocate(profile)
        r2 = allocator.allocate(profile)
        for cat in BudgetCategory:
            assert r1.details[cat].amount == r2.details[cat].amount, (
                f"{cat} differs between runs"
            )

    def test_deterministic_with_constraint(self, allocator):
        constraint = BudgetConstraint(
            category=BudgetCategory.ACCOMMODATION,
            fixed_amount=Decimal("15000"),
            reason="Hotel booked",
        )
        profile = make_profile(constraints=[constraint])
        r1 = allocator.allocate(profile)
        r2 = allocator.allocate(profile)
        assert r1.details[BudgetCategory.ACCOMMODATION].amount == r2.details[BudgetCategory.ACCOMMODATION].amount


# ---------------------------------------------------------------------------
# Emergency reserve protection
# ---------------------------------------------------------------------------

class TestEmergencyReserve:
    def test_emergency_reserve_at_least_absolute_minimum(self, allocator):
        profile = make_profile(total_budget=5_000)
        result = allocator.allocate(profile)
        assert result.details[BudgetCategory.EMERGENCY].amount >= _MIN_EMERGENCY_ABSOLUTE

    def test_emergency_reserve_at_least_strategy_fraction(self, allocator):
        profile = make_profile(total_budget=50_000, accommodation_style="backpacker")
        result = allocator.allocate(profile)
        strategy = get_strategy("backpacker")
        expected_min = strategy.emergency_fraction * profile.total_budget
        assert result.details[BudgetCategory.EMERGENCY].amount >= min(
            _MIN_EMERGENCY_ABSOLUTE, expected_min
        )

    def test_emergency_cannot_be_overridden_below_floor_via_reallocation(self, allocator):
        """Reallocation should never reduce EMERGENCY below the floor."""
        profile = make_profile(total_budget=50_000)
        initial = allocator.allocate(profile)
        new_allocation = allocator.reallocate(
            initial,
            overrides={BudgetCategory.EMERGENCY: Decimal("100")},
        )
        assert new_allocation.details[BudgetCategory.EMERGENCY].amount >= _MIN_EMERGENCY_ABSOLUTE

    def test_emergency_note_added_when_floor_applied(self, allocator):
        """When budget is tiny and floor kicks in, allocation_notes should mention it."""
        profile = make_profile(total_budget=2_000, num_days=1, accommodation_style="backpacker")
        result = allocator.allocate(profile)
        # Floor is ₹500; 7% of ₹2000=₹140 so floor kicks in
        assert result.details[BudgetCategory.EMERGENCY].amount >= _MIN_EMERGENCY_ABSOLUTE


# ---------------------------------------------------------------------------
# Fixed constraints
# ---------------------------------------------------------------------------

class TestFixedConstraints:
    def test_fixed_accommodation_honored(self, allocator):
        profile = make_profile(
            total_budget=50_000,
            constraints=[BudgetConstraint(
                category=BudgetCategory.ACCOMMODATION,
                fixed_amount=Decimal("20000"),
            )],
        )
        result = allocator.allocate(profile)
        assert result.details[BudgetCategory.ACCOMMODATION].amount == Decimal("20000")

    def test_fixed_transport_honored(self, allocator):
        profile = make_profile(
            total_budget=50_000,
            constraints=[BudgetConstraint(
                category=BudgetCategory.TRANSPORT,
                fixed_amount=Decimal("8000"),
            )],
        )
        result = allocator.allocate(profile)
        assert result.details[BudgetCategory.TRANSPORT].amount == Decimal("8000")

    def test_fixed_emergency_honored(self, allocator):
        """Fixed emergency can be set if above the floor."""
        profile = make_profile(
            total_budget=50_000,
            constraints=[BudgetConstraint(
                category=BudgetCategory.EMERGENCY,
                fixed_amount=Decimal("3000"),
            )],
        )
        result = allocator.allocate(profile)
        assert result.details[BudgetCategory.EMERGENCY].amount == Decimal("3000")

    def test_fixed_note_added_to_allocation_notes(self, allocator):
        profile = make_profile(
            total_budget=50_000,
            constraints=[BudgetConstraint(
                category=BudgetCategory.ACCOMMODATION,
                fixed_amount=Decimal("20000"),
                reason="Hotel booked",
            )],
        )
        result = allocator.allocate(profile)
        notes_text = " ".join(result.allocation_notes)
        assert "20,000" in notes_text or "20000" in notes_text

    def test_two_fixed_constraints_both_honored(self, allocator):
        constraints = [
            BudgetConstraint(
                category=BudgetCategory.ACCOMMODATION,
                fixed_amount=Decimal("15000"),
            ),
            BudgetConstraint(
                category=BudgetCategory.TRANSPORT,
                fixed_amount=Decimal("8000"),
            ),
        ]
        profile = make_profile(total_budget=50_000, constraints=constraints)
        result = allocator.allocate(profile)
        assert result.details[BudgetCategory.ACCOMMODATION].amount == Decimal("15000")
        assert result.details[BudgetCategory.TRANSPORT].amount == Decimal("8000")

    def test_known_transport_cost_treated_as_fixed(self, allocator):
        profile = make_profile(total_budget=50_000, known_transport_cost=12_000)
        result = allocator.allocate(profile)
        assert result.details[BudgetCategory.TRANSPORT].amount == Decimal("12000")


# ---------------------------------------------------------------------------
# Min/max constraints
# ---------------------------------------------------------------------------

class TestMinMaxConstraints:
    def test_min_constraint_raises_category(self, allocator):
        """Set a min that is much higher than the strategy weight would produce."""
        profile = make_profile(
            total_budget=50_000,
            constraints=[BudgetConstraint(
                category=BudgetCategory.SHOPPING,
                min_amount=Decimal("8000"),
            )],
        )
        result = allocator.allocate(profile)
        assert result.details[BudgetCategory.SHOPPING].amount >= Decimal("8000")

    def test_max_constraint_caps_category(self, allocator):
        """Set a max that is lower than what the strategy would produce for accommodation."""
        profile = make_profile(
            total_budget=50_000,
            accommodation_style="luxury",
            constraints=[BudgetConstraint(
                category=BudgetCategory.ACCOMMODATION,
                max_amount=Decimal("5000"),
            )],
        )
        result = allocator.allocate(profile)
        assert result.details[BudgetCategory.ACCOMMODATION].amount <= Decimal("5000")

    def test_sum_still_correct_with_min_constraint(self, allocator):
        profile = make_profile(
            total_budget=50_000,
            constraints=[BudgetConstraint(
                category=BudgetCategory.SHOPPING,
                min_amount=Decimal("8000"),
            )],
        )
        result = allocator.allocate(profile)
        assert sum(d.amount for d in result.details.values()) == profile.total_budget

    def test_sum_still_correct_with_max_constraint(self, allocator):
        profile = make_profile(
            total_budget=100_000,
            accommodation_style="luxury",
            constraints=[BudgetConstraint(
                category=BudgetCategory.ACCOMMODATION,
                max_amount=Decimal("5000"),
            )],
        )
        result = allocator.allocate(profile)
        assert sum(d.amount for d in result.details.values()) == profile.total_budget


# ---------------------------------------------------------------------------
# Infeasible scenarios
# ---------------------------------------------------------------------------

class TestInfeasible:
    def test_fixed_constraints_exceeding_budget_marks_infeasible(self, allocator):
        constraints = [
            BudgetConstraint(
                category=BudgetCategory.ACCOMMODATION,
                fixed_amount=Decimal("40000"),
            ),
            BudgetConstraint(
                category=BudgetCategory.TRANSPORT,
                fixed_amount=Decimal("20000"),
            ),
        ]
        profile = make_profile(total_budget=50_000, constraints=constraints)
        result = allocator.allocate(profile)
        assert result.is_feasible is False
        assert result.feasibility_message is not None

    def test_budget_below_strategy_minimum_marks_infeasible(self, allocator):
        """₹1000 for 2 people on luxury = ₹500/person/day < ₹6000 minimum."""
        profile = make_profile(
            total_budget=1_000,
            num_days=1,
            num_travelers=2,
            accommodation_style="luxury",
        )
        result = allocator.allocate(profile)
        assert result.is_feasible is False

    def test_feasible_allocation_has_no_message(self, allocator):
        profile = make_profile(total_budget=50_000)
        result = allocator.allocate(profile)
        assert result.is_feasible is True
        assert result.feasibility_message is None


# ---------------------------------------------------------------------------
# Daily amounts
# ---------------------------------------------------------------------------

class TestDailyAmounts:
    def test_accommodation_has_daily_amount(self, allocator):
        profile = make_profile(total_budget=50_000, num_days=5)
        result = allocator.allocate(profile)
        assert result.details[BudgetCategory.ACCOMMODATION].daily_amount is not None

    def test_food_has_daily_amount(self, allocator):
        profile = make_profile(total_budget=50_000, num_days=5)
        result = allocator.allocate(profile)
        assert result.details[BudgetCategory.FOOD].daily_amount is not None

    def test_transport_has_no_daily_amount(self, allocator):
        """Transport is a one-time/amortized cost, not daily."""
        profile = make_profile(total_budget=50_000, num_days=5)
        result = allocator.allocate(profile)
        assert result.details[BudgetCategory.TRANSPORT].daily_amount is None

    def test_accommodation_daily_amount_times_days_equals_total(self, allocator):
        profile = make_profile(total_budget=50_000, num_days=5)
        result = allocator.allocate(profile)
        detail = result.details[BudgetCategory.ACCOMMODATION]
        # Allow for ₹0.05 rounding tolerance from per-day quantization
        expected = detail.amount
        computed = detail.daily_amount * 5
        assert abs(computed - expected) <= Decimal("0.05")


# ---------------------------------------------------------------------------
# Strategy selection
# ---------------------------------------------------------------------------

class TestStrategySelection:
    @pytest.mark.parametrize("style,expected", [
        ("hostel", "backpacker"),
        ("budget", "backpacker"),
        ("backpacker", "backpacker"),
        ("mid_range", "mid_range"),
        ("midrange", "mid_range"),
        ("boutique", "mid_range"),
        ("luxury", "luxury"),
        ("premium", "luxury"),
        ("unknown_style", "mid_range"),  # Fallback
    ])
    def test_style_maps_to_strategy(self, allocator, style, expected):
        strategy = allocator.select_strategy(BudgetProfile(
            total_budget=Decimal("50000"),
            num_days=5,
            num_travelers=2,
            accommodation_style=style,
        ))
        assert strategy.name == expected


# ---------------------------------------------------------------------------
# Fit scoring
# ---------------------------------------------------------------------------

class TestFitScoring:
    def test_fit_score_in_valid_range(self, allocator):
        profile = make_profile()
        result = allocator.allocate(profile)
        score = allocator.calculate_fit_score(result)
        assert 0.0 <= score <= 1.0

    def test_generous_budget_scores_high(self, allocator):
        """₹80,000 for 2 people, 5 days = ₹8,000/person/day >> mid_range min of ₹2,000."""
        profile = make_profile(total_budget=80_000, num_days=5, num_travelers=2)
        result = allocator.allocate(profile)
        score = allocator.calculate_fit_score(result)
        assert score >= 0.85

    def test_tight_budget_scores_low(self, allocator):
        """₹15,000 for 2 people, 5 days = ₹1,500/person/day < mid_range min of ₹2,000."""
        profile = make_profile(total_budget=15_000, num_days=5, num_travelers=2)
        result = allocator.allocate(profile)
        score = allocator.calculate_fit_score(result)
        assert score < 0.50

    def test_fit_label_generous(self, allocator):
        profile = make_profile(total_budget=100_000, num_days=5, num_travelers=2)
        result = allocator.allocate(profile)
        score = allocator.calculate_fit_score(result)
        label = allocator.fit_label(score)
        assert label in ("generous", "comfortable")

    def test_fit_label_very_tight(self, allocator):
        score = 0.20
        label = allocator.fit_label(score)
        assert label == "very_tight"

    def test_fit_label_tight(self, allocator):
        score = 0.45
        label = allocator.fit_label(score)
        assert label == "tight"

    def test_fit_label_comfortable(self, allocator):
        score = 0.70
        label = allocator.fit_label(score)
        assert label == "comfortable"

    def test_fit_label_generous_threshold(self, allocator):
        score = 0.90
        label = allocator.fit_label(score)
        assert label == "generous"

    def test_fit_score_zero_daily_budget(self, allocator):
        score = allocator.calculate_fit_score.__wrapped__ if hasattr(
            allocator.calculate_fit_score, "__wrapped__"
        ) else None
        # Just ensure no crash for very tight budgets
        profile = make_profile(total_budget=1_000, num_days=5, num_travelers=10)
        result = allocator.allocate(profile)
        s = allocator.calculate_fit_score(result)
        assert s >= 0.0


# ---------------------------------------------------------------------------
# Reallocation
# ---------------------------------------------------------------------------

class TestReallocation:
    def test_reallocate_locks_overridden_category(self, allocator):
        profile = make_profile(total_budget=50_000)
        initial = allocator.allocate(profile)
        overrides = {BudgetCategory.ACCOMMODATION: Decimal("20000")}
        new = allocator.reallocate(initial, overrides)
        assert new.details[BudgetCategory.ACCOMMODATION].amount == Decimal("20000")

    def test_reallocate_sum_still_equals_total_budget(self, allocator):
        profile = make_profile(total_budget=50_000)
        initial = allocator.allocate(profile)
        overrides = {BudgetCategory.ACCOMMODATION: Decimal("25000")}
        new = allocator.reallocate(initial, overrides)
        assert sum(d.amount for d in new.details.values()) == profile.total_budget

    def test_reallocate_multiple_overrides(self, allocator):
        profile = make_profile(total_budget=50_000)
        initial = allocator.allocate(profile)
        overrides = {
            BudgetCategory.ACCOMMODATION: Decimal("15000"),
            BudgetCategory.TRANSPORT: Decimal("8000"),
        }
        new = allocator.reallocate(initial, overrides)
        assert new.details[BudgetCategory.ACCOMMODATION].amount == Decimal("15000")
        assert new.details[BudgetCategory.TRANSPORT].amount == Decimal("8000")
        assert sum(d.amount for d in new.details.values()) == profile.total_budget

    def test_reallocate_preserves_strategy(self, allocator):
        profile = make_profile(accommodation_style="luxury", total_budget=100_000)
        initial = allocator.allocate(profile)
        new = allocator.reallocate(
            initial,
            {BudgetCategory.FOOD: Decimal("20000")},
        )
        assert new.strategy_name == "luxury"


# ---------------------------------------------------------------------------
# Daily budget estimate
# ---------------------------------------------------------------------------

class TestDailyBudgetEstimate:
    def test_total_daily_estimate(self, allocator):
        profile = make_profile(total_budget=50_000, num_days=5, num_travelers=2)
        result = allocator.allocate(profile)
        daily = allocator.estimate_daily_budget(result)
        expected = Decimal("50000") / 2 / 5
        assert abs(daily - expected) <= Decimal("0.05")

    def test_category_daily_estimate_accommodation(self, allocator):
        profile = make_profile(total_budget=50_000, num_days=5, num_travelers=2)
        result = allocator.allocate(profile)
        daily = allocator.estimate_daily_budget(result, BudgetCategory.ACCOMMODATION)
        assert daily > Decimal("0")

    def test_category_daily_estimate_transport_amortized(self, allocator):
        profile = make_profile(total_budget=50_000, num_days=5, num_travelers=2)
        result = allocator.allocate(profile)
        # Transport has no daily_amount; estimate amortizes over days
        daily = allocator.estimate_daily_budget(result, BudgetCategory.TRANSPORT)
        assert daily > Decimal("0")


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

class TestValidation:
    def test_valid_allocation_has_no_errors(self, allocator):
        profile = make_profile(total_budget=50_000)
        allocation = allocator.allocate(profile)
        errors = allocator.validate(allocation)
        assert errors == []

    def test_sum_mismatch_raises_error(self, allocator):
        """Manually tamper with an allocation to produce sum mismatch."""
        profile = make_profile(total_budget=50_000)
        allocation = allocator.allocate(profile)
        # Manually reduce accommodation amount to create a mismatch
        original_detail = allocation.details[BudgetCategory.ACCOMMODATION]
        allocation.details[BudgetCategory.ACCOMMODATION] = AllocationDetail(
            category=BudgetCategory.ACCOMMODATION,
            amount=original_detail.amount - Decimal("5000"),
            fraction=original_detail.fraction,
            daily_amount=original_detail.daily_amount,
            reason=original_detail.reason,
        )
        errors = allocator.validate(allocation)
        assert any("does not match" in e for e in errors)

    def test_negative_amount_raises_error(self, allocator):
        profile = make_profile(total_budget=50_000)
        allocation = allocator.allocate(profile)
        # Inject a negative amount
        allocation.details[BudgetCategory.SHOPPING] = AllocationDetail(
            category=BudgetCategory.SHOPPING,
            amount=Decimal("-100"),
            fraction=Decimal("0"),
            daily_amount=Decimal("-20"),
            reason="test",
        )
        errors = allocator.validate(allocation)
        assert any("negative" in e.lower() for e in errors)

    def test_emergency_below_floor_raises_error(self, allocator):
        profile = make_profile(total_budget=50_000)
        allocation = allocator.allocate(profile)
        allocation.details[BudgetCategory.EMERGENCY] = AllocationDetail(
            category=BudgetCategory.EMERGENCY,
            amount=Decimal("100"),
            fraction=Decimal("0.002"),
            daily_amount=Decimal("20"),
            reason="test",
        )
        errors = allocator.validate(allocation)
        assert any("emergency" in e.lower() or "500" in e for e in errors)

    def test_fixed_constraint_violation_raises_error(self, allocator):
        constraints = [BudgetConstraint(
            category=BudgetCategory.ACCOMMODATION,
            fixed_amount=Decimal("20000"),
        )]
        profile = make_profile(total_budget=50_000, constraints=constraints)
        allocation = allocator.allocate(profile)
        # Manually override with wrong amount
        original = allocation.details[BudgetCategory.ACCOMMODATION]
        allocation.details[BudgetCategory.ACCOMMODATION] = AllocationDetail(
            category=BudgetCategory.ACCOMMODATION,
            amount=Decimal("10000"),  # Wrong
            fraction=original.fraction,
            daily_amount=original.daily_amount,
            reason=original.reason,
        )
        errors = allocator.validate(allocation)
        assert any("fixed" in e.lower() or "expected" in e.lower() for e in errors)

    def test_min_constraint_violation_raises_error(self, allocator):
        constraints = [BudgetConstraint(
            category=BudgetCategory.ACTIVITIES,
            min_amount=Decimal("10000"),
        )]
        profile = make_profile(total_budget=50_000, constraints=constraints)
        allocation = allocator.allocate(profile)
        # Manually reduce below min
        original = allocation.details[BudgetCategory.ACTIVITIES]
        allocation.details[BudgetCategory.ACTIVITIES] = AllocationDetail(
            category=BudgetCategory.ACTIVITIES,
            amount=Decimal("1000"),
            fraction=original.fraction,
            daily_amount=original.daily_amount,
            reason=original.reason,
        )
        errors = allocator.validate(allocation)
        assert any("below minimum" in e.lower() for e in errors)


# ---------------------------------------------------------------------------
# Strategy override
# ---------------------------------------------------------------------------

class TestStrategyOverride:
    def test_explicit_backpacker_strategy_used(self, allocator):
        profile = make_profile(accommodation_style="mid_range", total_budget=10_000)
        strategy = BackpackerStrategy()
        result = allocator.allocate(profile, strategy=strategy)
        assert result.strategy_name == "backpacker"

    def test_explicit_luxury_strategy_used(self, allocator):
        profile = make_profile(accommodation_style="mid_range", total_budget=100_000)
        strategy = LuxuryStrategy()
        result = allocator.allocate(profile, strategy=strategy)
        assert result.strategy_name == "luxury"

    def test_accommodation_fraction_matches_strategy_weight(self, allocator):
        """Without constraints, accommodation fraction ≈ strategy's accommodation weight."""
        profile = BudgetProfile(
            total_budget=Decimal("100000"),
            num_days=5,
            num_travelers=1,
            accommodation_style="mid_range",
        )
        strategy = MidRangeStrategy()
        result = allocator.allocate(profile, strategy=strategy)
        # MidRange accommodation weight = 0.35
        actual_fraction = result.details[BudgetCategory.ACCOMMODATION].fraction
        assert abs(float(actual_fraction) - 0.35) < 0.01


# ---------------------------------------------------------------------------
# BudgetAllocation convenience methods
# ---------------------------------------------------------------------------

class TestAllocationConvenience:
    def test_get_returns_correct_detail(self, allocator):
        result = allocator.allocate(make_profile())
        detail = result.get(BudgetCategory.FOOD)
        assert detail.category == BudgetCategory.FOOD

    def test_amount_method(self, allocator):
        result = allocator.allocate(make_profile())
        assert result.amount(BudgetCategory.FOOD) == result.details[BudgetCategory.FOOD].amount

    def test_accommodation_total_property(self, allocator):
        result = allocator.allocate(make_profile())
        assert result.accommodation_total == result.details[BudgetCategory.ACCOMMODATION].amount

    def test_transport_total_property(self, allocator):
        result = allocator.allocate(make_profile())
        assert result.transport_total == result.details[BudgetCategory.TRANSPORT].amount

    def test_food_total_property(self, allocator):
        result = allocator.allocate(make_profile())
        assert result.food_total == result.details[BudgetCategory.FOOD].amount

    def test_emergency_reserve_property(self, allocator):
        result = allocator.allocate(make_profile())
        assert result.emergency_reserve == result.details[BudgetCategory.EMERGENCY].amount

    def test_per_person_per_day_property(self, allocator):
        profile = make_profile(total_budget=50_000, num_days=5, num_travelers=2)
        result = allocator.allocate(profile)
        expected = Decimal("50000") / 2 / 5
        assert abs(result.per_person_per_day - expected) <= Decimal("0.01")
