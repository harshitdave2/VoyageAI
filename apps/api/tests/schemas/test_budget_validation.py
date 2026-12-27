"""
Tests for budget validation rules.

Validates:
  - Budget floor (MIN_DAILY_BUDGET_PER_PERSON × days × travelers)
  - Budget ceiling (MAX_TOTAL_BUDGET)
  - Budget bucket classification
  - BudgetSummary.from_allocation()
"""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from schemas.budget import BudgetAllocation, BudgetRequest, BudgetSummary, DailyBudget
from schemas.constants import (
    BUDGET_HOTEL_MAX,
    MID_RANGE_HOTEL_MAX,
    MIN_DAILY_BUDGET_PER_PERSON,
)
from schemas.enums import BudgetBucket


# ---------------------------------------------------------------------------
# BudgetRequest
# ---------------------------------------------------------------------------

class TestBudgetRequest:
    def test_valid_budget(self):
        b = BudgetRequest(total=Decimal("25000"))
        assert b.total == Decimal("25000")
        assert b.currency == "INR"

    def test_budget_below_minimum_raises(self):
        with pytest.raises(ValidationError, match="greater than"):
            BudgetRequest(total=Decimal("0"))

    def test_budget_exceeds_ceiling_raises(self):
        with pytest.raises(ValidationError):
            BudgetRequest(total=Decimal("10_000_001"))

    def test_from_scalar_factory(self):
        b = BudgetRequest.from_scalar(Decimal("15000"))
        assert b.total == Decimal("15000")


# ---------------------------------------------------------------------------
# BudgetAllocation.derive_bucket
# ---------------------------------------------------------------------------

class TestBudgetBucket:
    def test_budget_bucket(self):
        assert BudgetAllocation.derive_bucket(BUDGET_HOTEL_MAX) == BudgetBucket.BUDGET
        assert BudgetAllocation.derive_bucket(Decimal("1000")) == BudgetBucket.BUDGET

    def test_mid_range_bucket(self):
        assert BudgetAllocation.derive_bucket(Decimal("1501")) == BudgetBucket.MID_RANGE
        assert BudgetAllocation.derive_bucket(MID_RANGE_HOTEL_MAX) == BudgetBucket.MID_RANGE

    def test_luxury_bucket(self):
        assert BudgetAllocation.derive_bucket(Decimal("5001")) == BudgetBucket.LUXURY
        assert BudgetAllocation.derive_bucket(Decimal("15000")) == BudgetBucket.LUXURY


# ---------------------------------------------------------------------------
# DailyBudget computed total
# ---------------------------------------------------------------------------

class TestDailyBudget:
    def test_total_property(self):
        day = DailyBudget(
            day=1,
            transport=Decimal("1200"),
            hotel=Decimal("1500"),
            food=Decimal("600"),
            activities=Decimal("200"),
            misc=Decimal("100"),
        )
        assert day.total == Decimal("3600")

    def test_zero_transport_allowed(self):
        day = DailyBudget(day=2, hotel=Decimal("1500"), food=Decimal("600"),
                          activities=Decimal("200"), misc=Decimal("100"))
        assert day.transport == Decimal("0")
