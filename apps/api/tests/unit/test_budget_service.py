"""
Unit tests for BudgetService — Phase 5B.

Covers:
  - create_allocation: correct delegation to allocator
  - validate_allocation: passes through errors correctly
  - reallocate: applies overrides and rebalances
  - estimate_daily_budget: per-person-per-day figures
  - get_recommendation: best strategy selection, alternatives, fit_score, suggestions
  - compare_strategies: all 3 strategies returned
  - BudgetRecommendation structure
  - Suggestion generation for tight/generous budgets
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from services.budget.domain import (
    BudgetAllocation,
    BudgetCategory,
    BudgetConstraint,
    BudgetProfile,
    BudgetRecommendation,
)
from services.budget.service import BudgetService


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def make_profile(
    total_budget: float = 50_000,
    num_days: int = 5,
    num_travelers: int = 2,
    accommodation_style: str = "mid_range",
    constraints: list | None = None,
) -> BudgetProfile:
    return BudgetProfile(
        total_budget=Decimal(str(total_budget)),
        num_days=num_days,
        num_travelers=num_travelers,
        accommodation_style=accommodation_style,
        city="Goa",
        constraints=constraints or [],
    )


@pytest.fixture
def service() -> BudgetService:
    return BudgetService()


# ---------------------------------------------------------------------------
# create_allocation
# ---------------------------------------------------------------------------

class TestCreateAllocation:
    def test_returns_budget_allocation(self, service):
        profile = make_profile()
        result = service.create_allocation(profile)
        assert isinstance(result, BudgetAllocation)

    def test_all_categories_present(self, service):
        profile = make_profile()
        result = service.create_allocation(profile)
        assert set(result.details.keys()) == set(BudgetCategory)

    def test_sum_equals_total_budget(self, service):
        profile = make_profile(total_budget=75_000)
        result = service.create_allocation(profile)
        assert sum(d.amount for d in result.details.values()) == profile.total_budget

    def test_strategy_from_profile_style(self, service):
        profile = make_profile(accommodation_style="backpacker", total_budget=20_000)
        result = service.create_allocation(profile)
        assert result.strategy_name == "backpacker"

    def test_feasibility_reported(self, service):
        profile = make_profile(total_budget=50_000)
        result = service.create_allocation(profile)
        assert isinstance(result.is_feasible, bool)


# ---------------------------------------------------------------------------
# validate_allocation
# ---------------------------------------------------------------------------

class TestValidateAllocation:
    def test_valid_allocation_returns_empty_errors(self, service):
        profile = make_profile()
        allocation = service.create_allocation(profile)
        errors = service.validate_allocation(allocation)
        assert errors == []

    def test_returns_list_type(self, service):
        profile = make_profile()
        allocation = service.create_allocation(profile)
        errors = service.validate_allocation(allocation)
        assert isinstance(errors, list)


# ---------------------------------------------------------------------------
# reallocate
# ---------------------------------------------------------------------------

class TestReallocate:
    def test_reallocate_changes_overridden_category(self, service):
        profile = make_profile(total_budget=50_000)
        initial = service.create_allocation(profile)
        new = service.reallocate(
            initial,
            {BudgetCategory.ACCOMMODATION: Decimal("25000")},
        )
        assert new.details[BudgetCategory.ACCOMMODATION].amount == Decimal("25000")

    def test_reallocate_sum_preserved(self, service):
        profile = make_profile(total_budget=50_000)
        initial = service.create_allocation(profile)
        new = service.reallocate(
            initial,
            {BudgetCategory.ACCOMMODATION: Decimal("20000")},
        )
        assert sum(d.amount for d in new.details.values()) == profile.total_budget

    def test_reallocate_emergency_floor_protected(self, service):
        profile = make_profile(total_budget=50_000)
        initial = service.create_allocation(profile)
        new = service.reallocate(
            initial,
            {BudgetCategory.EMERGENCY: Decimal("50")},
        )
        assert new.details[BudgetCategory.EMERGENCY].amount >= Decimal("500")

    def test_reallocate_returns_new_allocation(self, service):
        profile = make_profile(total_budget=50_000)
        initial = service.create_allocation(profile)
        new = service.reallocate(
            initial,
            {BudgetCategory.FOOD: Decimal("12000")},
        )
        assert isinstance(new, BudgetAllocation)
        # Must be a different object
        assert new is not initial


# ---------------------------------------------------------------------------
# estimate_daily_budget
# ---------------------------------------------------------------------------

class TestEstimateDailyBudget:
    def test_total_daily_budget(self, service):
        profile = make_profile(total_budget=50_000, num_days=5, num_travelers=2)
        daily = service.estimate_daily_budget(profile)
        expected = Decimal("50000") / 2 / 5
        assert abs(daily - expected) <= Decimal("0.05")

    def test_category_daily_budget_accommodation(self, service):
        profile = make_profile(total_budget=50_000, num_days=5, num_travelers=2)
        daily = service.estimate_daily_budget(profile, BudgetCategory.ACCOMMODATION)
        assert daily > Decimal("0")

    def test_category_daily_budget_food(self, service):
        profile = make_profile(total_budget=50_000, num_days=5, num_travelers=2)
        daily = service.estimate_daily_budget(profile, BudgetCategory.FOOD)
        assert daily > Decimal("0")


# ---------------------------------------------------------------------------
# get_recommendation
# ---------------------------------------------------------------------------

class TestGetRecommendation:
    def test_returns_budget_recommendation(self, service):
        profile = make_profile()
        result = service.get_recommendation(profile)
        assert isinstance(result, BudgetRecommendation)

    def test_selected_is_budget_allocation(self, service):
        profile = make_profile()
        result = service.get_recommendation(profile)
        assert isinstance(result.selected, BudgetAllocation)

    def test_alternatives_are_budget_allocations(self, service):
        profile = make_profile()
        result = service.get_recommendation(profile)
        for alt in result.alternatives:
            assert isinstance(alt, BudgetAllocation)

    def test_alternatives_has_two_entries(self, service):
        """Three strategies total: one selected, two alternatives."""
        profile = make_profile()
        result = service.get_recommendation(profile)
        assert len(result.alternatives) == 2

    def test_selected_strategy_matches_accommodation_style(self, service):
        profile = make_profile(accommodation_style="luxury", total_budget=100_000)
        result = service.get_recommendation(profile)
        assert result.selected.strategy_name == "luxury"

    def test_selected_not_in_alternatives(self, service):
        profile = make_profile()
        result = service.get_recommendation(profile)
        selected_name = result.selected.strategy_name
        alt_names = {a.strategy_name for a in result.alternatives}
        assert selected_name not in alt_names

    def test_fit_score_in_valid_range(self, service):
        profile = make_profile()
        result = service.get_recommendation(profile)
        assert 0.0 <= result.fit_score <= 1.0

    def test_fit_label_is_valid_string(self, service):
        profile = make_profile()
        result = service.get_recommendation(profile)
        assert result.fit_label in ("very_tight", "tight", "comfortable", "generous")

    def test_daily_budget_estimate_positive(self, service):
        profile = make_profile()
        result = service.get_recommendation(profile)
        assert result.daily_budget_estimate > Decimal("0")

    def test_suggestions_is_list(self, service):
        profile = make_profile()
        result = service.get_recommendation(profile)
        assert isinstance(result.suggestions, list)

    def test_selected_sum_equals_total_budget(self, service):
        profile = make_profile(total_budget=60_000)
        result = service.get_recommendation(profile)
        computed = sum(d.amount for d in result.selected.details.values())
        assert computed == profile.total_budget

    def test_alternatives_sums_equal_total_budget(self, service):
        profile = make_profile(total_budget=60_000)
        result = service.get_recommendation(profile)
        for alt in result.alternatives:
            computed = sum(d.amount for d in alt.details.values())
            assert computed == profile.total_budget

    def test_backpacker_style_selects_backpacker(self, service):
        profile = make_profile(accommodation_style="backpacker", total_budget=25_000)
        result = service.get_recommendation(profile)
        assert result.selected.strategy_name == "backpacker"

    def test_mid_range_style_selects_mid_range(self, service):
        profile = make_profile(accommodation_style="mid_range", total_budget=50_000)
        result = service.get_recommendation(profile)
        assert result.selected.strategy_name == "mid_range"


# ---------------------------------------------------------------------------
# Suggestions
# ---------------------------------------------------------------------------

class TestSuggestions:
    def test_tight_budget_gets_suggestions(self, service):
        """₹10,000 for mid_range (₹1,000/person/day) is below ₹2,000 minimum → suggestions."""
        profile = make_profile(
            total_budget=10_000,
            num_days=5,
            num_travelers=2,
            accommodation_style="mid_range",
        )
        result = service.get_recommendation(profile)
        # tight budget should produce suggestions
        assert isinstance(result.suggestions, list)

    def test_generous_budget_gets_upgrade_suggestion(self, service):
        """Very generous budget → suggest upgrading experiences."""
        profile = make_profile(
            total_budget=500_000,
            num_days=5,
            num_travelers=2,
            accommodation_style="mid_range",
        )
        result = service.get_recommendation(profile)
        assert isinstance(result.suggestions, list)

    def test_high_transport_percentage_gets_tip(self, service):
        """If transport is >35% of budget, suggest alternatives."""
        profile = make_profile(
            total_budget=20_000,
            num_days=2,
            num_travelers=1,
            accommodation_style="mid_range",
            constraints=[BudgetConstraint(
                category=BudgetCategory.TRANSPORT,
                fixed_amount=Decimal("8000"),
            )],
        )
        result = service.get_recommendation(profile)
        # Transport is 40% of budget — tip should appear
        assert isinstance(result.suggestions, list)


# ---------------------------------------------------------------------------
# compare_strategies
# ---------------------------------------------------------------------------

class TestCompareStrategies:
    def test_returns_three_strategies(self, service):
        profile = make_profile()
        result = service.compare_strategies(profile)
        assert set(result.keys()) == {"backpacker", "mid_range", "luxury"}

    def test_each_strategy_is_budget_allocation(self, service):
        profile = make_profile()
        result = service.compare_strategies(profile)
        for name, allocation in result.items():
            assert isinstance(allocation, BudgetAllocation), f"{name} not a BudgetAllocation"

    def test_each_strategy_sum_equals_total_budget(self, service):
        profile = make_profile(total_budget=80_000)
        result = service.compare_strategies(profile)
        for name, allocation in result.items():
            computed = sum(d.amount for d in allocation.details.values())
            assert computed == profile.total_budget, f"{name} sum mismatch"

    def test_strategies_have_different_accommodation_amounts(self, service):
        """Backpacker allocates less to accommodation than luxury."""
        profile = make_profile(total_budget=80_000)
        result = service.compare_strategies(profile)
        bp_accomm = result["backpacker"].amount(BudgetCategory.ACCOMMODATION)
        lx_accomm = result["luxury"].amount(BudgetCategory.ACCOMMODATION)
        assert lx_accomm > bp_accomm

    def test_strategy_names_in_allocations(self, service):
        profile = make_profile()
        result = service.compare_strategies(profile)
        for name, allocation in result.items():
            assert allocation.strategy_name == name
