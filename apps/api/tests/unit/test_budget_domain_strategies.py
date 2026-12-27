"""
Unit tests for Budget domain and strategies — Phase 5B.

Covers:
  - BudgetCategory enum
  - BudgetConstraint validation
  - BudgetProfile properties
  - AllocationDetail structure
  - BudgetAllocation domain object
  - BudgetStrategy validation (weights sum, completeness)
  - BackpackerStrategy, MidRangeStrategy, LuxuryStrategy
  - get_strategy() factory
  - STRATEGY_REGISTRY
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from services.budget.domain import (
    AllocationDetail,
    BudgetAllocation,
    BudgetCategory,
    BudgetConstraint,
    BudgetProfile,
    CATEGORY_LABELS,
)
from services.budget.strategies import (
    BackpackerStrategy,
    BudgetStrategy,
    LuxuryStrategy,
    MidRangeStrategy,
    STRATEGY_REGISTRY,
    get_strategy,
)


# ---------------------------------------------------------------------------
# BudgetCategory enum
# ---------------------------------------------------------------------------

class TestBudgetCategory:
    def test_has_8_categories(self):
        assert len(BudgetCategory) == 8

    def test_emergency_category_exists(self):
        assert BudgetCategory.EMERGENCY == "emergency"

    def test_all_categories_have_labels(self):
        for cat in BudgetCategory:
            assert cat in CATEGORY_LABELS
            assert len(CATEGORY_LABELS[cat]) > 0

    def test_category_from_string(self):
        cat = BudgetCategory("accommodation")
        assert cat == BudgetCategory.ACCOMMODATION

    def test_category_names_are_lowercase(self):
        for cat in BudgetCategory:
            assert cat.value == cat.value.lower()


# ---------------------------------------------------------------------------
# BudgetConstraint validation
# ---------------------------------------------------------------------------

class TestBudgetConstraint:
    def test_valid_min_constraint(self):
        c = BudgetConstraint(
            category=BudgetCategory.FOOD,
            min_amount=Decimal("1000"),
        )
        assert c.min_amount == Decimal("1000")

    def test_valid_max_constraint(self):
        c = BudgetConstraint(
            category=BudgetCategory.SHOPPING,
            max_amount=Decimal("5000"),
        )
        assert c.max_amount == Decimal("5000")

    def test_valid_fixed_constraint(self):
        c = BudgetConstraint(
            category=BudgetCategory.ACCOMMODATION,
            fixed_amount=Decimal("20000"),
        )
        assert c.fixed_amount == Decimal("20000")

    def test_fixed_with_min_raises(self):
        with pytest.raises(ValueError, match="fixed_amount"):
            BudgetConstraint(
                category=BudgetCategory.FOOD,
                fixed_amount=Decimal("5000"),
                min_amount=Decimal("1000"),
            )

    def test_fixed_with_max_raises(self):
        with pytest.raises(ValueError, match="fixed_amount"):
            BudgetConstraint(
                category=BudgetCategory.FOOD,
                fixed_amount=Decimal("5000"),
                max_amount=Decimal("8000"),
            )

    def test_min_greater_than_max_raises(self):
        with pytest.raises(ValueError, match="min_amount"):
            BudgetConstraint(
                category=BudgetCategory.FOOD,
                min_amount=Decimal("10000"),
                max_amount=Decimal("5000"),
            )

    def test_min_equals_max_is_valid(self):
        c = BudgetConstraint(
            category=BudgetCategory.FOOD,
            min_amount=Decimal("5000"),
            max_amount=Decimal("5000"),
        )
        assert c.min_amount == c.max_amount

    def test_reason_defaults_to_empty(self):
        c = BudgetConstraint(category=BudgetCategory.MISC)
        assert c.reason == ""


# ---------------------------------------------------------------------------
# BudgetProfile
# ---------------------------------------------------------------------------

class TestBudgetProfile:
    def test_valid_profile(self):
        p = BudgetProfile(
            total_budget=Decimal("50000"),
            num_days=5,
            num_travelers=2,
            accommodation_style="mid_range",
        )
        assert p.total_budget == Decimal("50000")

    def test_zero_budget_raises(self):
        with pytest.raises(ValueError, match="positive"):
            BudgetProfile(
                total_budget=Decimal("0"),
                num_days=5,
                num_travelers=2,
                accommodation_style="mid_range",
            )

    def test_negative_budget_raises(self):
        with pytest.raises(ValueError, match="positive"):
            BudgetProfile(
                total_budget=Decimal("-1000"),
                num_days=5,
                num_travelers=2,
                accommodation_style="mid_range",
            )

    def test_zero_days_raises(self):
        with pytest.raises(ValueError, match="num_days"):
            BudgetProfile(
                total_budget=Decimal("50000"),
                num_days=0,
                num_travelers=2,
                accommodation_style="mid_range",
            )

    def test_zero_travelers_raises(self):
        with pytest.raises(ValueError, match="num_travelers"):
            BudgetProfile(
                total_budget=Decimal("50000"),
                num_days=5,
                num_travelers=0,
                accommodation_style="mid_range",
            )

    def test_budget_per_person(self):
        p = BudgetProfile(
            total_budget=Decimal("50000"),
            num_days=5,
            num_travelers=2,
            accommodation_style="mid_range",
        )
        assert p.budget_per_person == Decimal("25000")

    def test_budget_per_person_per_day(self):
        p = BudgetProfile(
            total_budget=Decimal("50000"),
            num_days=5,
            num_travelers=2,
            accommodation_style="mid_range",
        )
        # 50000 / 2 / 5 = 5000
        assert p.budget_per_person_per_day == Decimal("5000")

    def test_budget_per_person_per_day_rounds_correctly(self):
        p = BudgetProfile(
            total_budget=Decimal("10000"),
            num_days=3,
            num_travelers=2,
            accommodation_style="mid_range",
        )
        # 10000/2/3 = 1666.666... → rounds to 1666.67
        result = p.budget_per_person_per_day
        assert result == Decimal("1666.67")

    def test_currency_defaults_to_inr(self):
        p = BudgetProfile(
            total_budget=Decimal("50000"),
            num_days=5,
            num_travelers=2,
            accommodation_style="mid_range",
        )
        assert p.currency == "INR"

    def test_constraints_default_to_empty(self):
        p = BudgetProfile(
            total_budget=Decimal("50000"),
            num_days=5,
            num_travelers=2,
            accommodation_style="mid_range",
        )
        assert p.constraints == []

    def test_city_defaults_to_empty(self):
        p = BudgetProfile(
            total_budget=Decimal("50000"),
            num_days=5,
            num_travelers=2,
            accommodation_style="mid_range",
        )
        assert p.city == ""

    def test_include_transport_defaults_true(self):
        p = BudgetProfile(
            total_budget=Decimal("50000"),
            num_days=5,
            num_travelers=2,
            accommodation_style="mid_range",
        )
        assert p.include_transport is True


# ---------------------------------------------------------------------------
# Strategy weights validation
# ---------------------------------------------------------------------------

class TestStrategyWeights:
    @pytest.mark.parametrize("StrategyClass", [
        BackpackerStrategy,
        MidRangeStrategy,
        LuxuryStrategy,
    ])
    def test_weights_sum_to_one(self, StrategyClass):
        strategy = StrategyClass()
        total = sum(strategy.weights.values())
        assert abs(total - Decimal("1.00")) < Decimal("0.001"), (
            f"{strategy.name} weights sum to {total}, not 1.0"
        )

    @pytest.mark.parametrize("StrategyClass", [
        BackpackerStrategy,
        MidRangeStrategy,
        LuxuryStrategy,
    ])
    def test_all_8_categories_covered(self, StrategyClass):
        strategy = StrategyClass()
        missing = set(BudgetCategory) - set(strategy.weights.keys())
        assert not missing, f"{strategy.name} missing weights for: {missing}"

    @pytest.mark.parametrize("StrategyClass", [
        BackpackerStrategy,
        MidRangeStrategy,
        LuxuryStrategy,
    ])
    def test_all_weights_are_positive(self, StrategyClass):
        strategy = StrategyClass()
        for cat, weight in strategy.weights.items():
            assert weight > Decimal("0"), f"{strategy.name}.{cat} has non-positive weight"

    @pytest.mark.parametrize("StrategyClass", [
        BackpackerStrategy,
        MidRangeStrategy,
        LuxuryStrategy,
    ])
    def test_minimum_daily_budget_positive(self, StrategyClass):
        strategy = StrategyClass()
        assert strategy.minimum_daily_budget_per_person > Decimal("0")

    @pytest.mark.parametrize("StrategyClass", [
        BackpackerStrategy,
        MidRangeStrategy,
        LuxuryStrategy,
    ])
    def test_name_non_empty(self, StrategyClass):
        strategy = StrategyClass()
        assert isinstance(strategy.name, str) and len(strategy.name) > 0

    @pytest.mark.parametrize("StrategyClass", [
        BackpackerStrategy,
        MidRangeStrategy,
        LuxuryStrategy,
    ])
    def test_description_non_empty(self, StrategyClass):
        strategy = StrategyClass()
        assert isinstance(strategy.description, str) and len(strategy.description) > 0


# ---------------------------------------------------------------------------
# Strategy tier ordering
# ---------------------------------------------------------------------------

class TestStrategyTierOrdering:
    def test_luxury_minimum_greater_than_midrange(self):
        lux = LuxuryStrategy()
        mid = MidRangeStrategy()
        assert lux.minimum_daily_budget_per_person > mid.minimum_daily_budget_per_person

    def test_midrange_minimum_greater_than_backpacker(self):
        mid = MidRangeStrategy()
        bp = BackpackerStrategy()
        assert mid.minimum_daily_budget_per_person > bp.minimum_daily_budget_per_person

    def test_luxury_accommodation_fraction_highest(self):
        lux = LuxuryStrategy()
        mid = MidRangeStrategy()
        bp = BackpackerStrategy()
        lux_accomm = lux.weights[BudgetCategory.ACCOMMODATION]
        mid_accomm = mid.weights[BudgetCategory.ACCOMMODATION]
        bp_accomm = bp.weights[BudgetCategory.ACCOMMODATION]
        assert lux_accomm > mid_accomm >= bp_accomm

    def test_backpacker_emergency_fraction_highest(self):
        """Backpackers keep higher relative emergency since budget is thin."""
        lux = LuxuryStrategy()
        mid = MidRangeStrategy()
        bp = BackpackerStrategy()
        bp_emerg = bp.weights[BudgetCategory.EMERGENCY]
        mid_emerg = mid.weights[BudgetCategory.EMERGENCY]
        lux_emerg = lux.weights[BudgetCategory.EMERGENCY]
        assert bp_emerg >= mid_emerg >= lux_emerg


# ---------------------------------------------------------------------------
# get_strategy factory
# ---------------------------------------------------------------------------

class TestGetStrategy:
    def test_backpacker_from_name(self):
        s = get_strategy("backpacker")
        assert isinstance(s, BackpackerStrategy)

    def test_mid_range_from_name(self):
        s = get_strategy("mid_range")
        assert isinstance(s, MidRangeStrategy)

    def test_luxury_from_name(self):
        s = get_strategy("luxury")
        assert isinstance(s, LuxuryStrategy)

    def test_case_insensitive(self):
        s = get_strategy("BACKPACKER")
        assert isinstance(s, BackpackerStrategy)

    def test_unknown_strategy_raises(self):
        with pytest.raises(ValueError, match="Unknown strategy"):
            get_strategy("ultra_budget")

    def test_returns_new_instance_each_time(self):
        s1 = get_strategy("mid_range")
        s2 = get_strategy("mid_range")
        assert s1 is not s2


# ---------------------------------------------------------------------------
# STRATEGY_REGISTRY
# ---------------------------------------------------------------------------

class TestStrategyRegistry:
    def test_registry_has_3_strategies(self):
        assert len(STRATEGY_REGISTRY) == 3

    def test_registry_keys(self):
        assert set(STRATEGY_REGISTRY.keys()) == {"backpacker", "mid_range", "luxury"}

    def test_registry_values_are_strategy_classes(self):
        for name, cls in STRATEGY_REGISTRY.items():
            assert issubclass(cls, BudgetStrategy)


# ---------------------------------------------------------------------------
# AllocationDetail
# ---------------------------------------------------------------------------

class TestAllocationDetail:
    def test_construction(self):
        detail = AllocationDetail(
            category=BudgetCategory.FOOD,
            amount=Decimal("5000"),
            fraction=Decimal("0.10"),
            daily_amount=Decimal("1000"),
            reason="Test reason",
        )
        assert detail.category == BudgetCategory.FOOD
        assert detail.amount == Decimal("5000")
        assert detail.fraction == Decimal("0.10")
        assert detail.daily_amount == Decimal("1000")
        assert detail.reason == "Test reason"

    def test_transport_has_none_daily_amount(self):
        detail = AllocationDetail(
            category=BudgetCategory.TRANSPORT,
            amount=Decimal("10000"),
            fraction=Decimal("0.20"),
            daily_amount=None,
            reason="Inter-city",
        )
        assert detail.daily_amount is None
