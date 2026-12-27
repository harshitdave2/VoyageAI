"""
MidRangeStrategy — comfort-tier allocation weights.

Designed for 3-star hotel stays, sit-down restaurants, private taxis for
longer distances, and a mix of popular tourist activities.

Accommodation: 35% (3-star hotels ₹2,000–₹5,000/night per person)
Transport: 22% (3AC trains + short-haul flights when time-efficient)
Food: 22% (restaurant meals + café breakfasts)
Activities: 10% (full museum entries, guided tours, boat rides)
Emergency: 5% (standard 5% reserve)
Local Travel: 4% (app-based taxis + metro)
Shopping: 1.5%
Misc: 0.5%

Minimum viable spend: ₹2,000/person/day
"""

from __future__ import annotations

from decimal import Decimal

from services.budget.domain import BudgetCategory
from services.budget.strategies.base import BudgetStrategy


class MidRangeStrategy(BudgetStrategy):
    """
    Comfort-tier allocation for 3-star hotels and sit-down restaurants.
    Best fit for: couples, small families, business travelers.
    Budget target: ₹2,000 – ₹6,000 per person per day.
    """

    _WEIGHTS: dict[BudgetCategory, Decimal] = {
        BudgetCategory.ACCOMMODATION: Decimal("0.35"),
        BudgetCategory.TRANSPORT:     Decimal("0.22"),
        BudgetCategory.FOOD:          Decimal("0.22"),
        BudgetCategory.ACTIVITIES:    Decimal("0.10"),
        BudgetCategory.EMERGENCY:     Decimal("0.05"),
        BudgetCategory.LOCAL_TRAVEL:  Decimal("0.04"),
        BudgetCategory.SHOPPING:      Decimal("0.015"),
        BudgetCategory.MISC:          Decimal("0.005"),
    }

    def __init__(self) -> None:
        self.validate_weights()

    @property
    def name(self) -> str:
        return "mid_range"

    @property
    def description(self) -> str:
        return (
            "Comfort-tier allocation for 3-star hotels and restaurant dining. "
            "Balances comfort and cost across all categories. "
            "Best for travelers targeting ₹2,000–₹6,000/person/day."
        )

    @property
    def weights(self) -> dict[BudgetCategory, Decimal]:
        return dict(self._WEIGHTS)

    @property
    def minimum_daily_budget_per_person(self) -> Decimal:
        return Decimal("2000")
