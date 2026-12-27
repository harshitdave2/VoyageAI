"""
LuxuryStrategy — premium-tier allocation weights.

Designed for 4-5 star hotels, fine dining, business/first-class transport,
private transfers, and premium experiences.

Accommodation: 40% (resort / luxury hotel stays at ₹8,000–₹30,000+/night)
Transport: 18% (business class flights, 1AC trains, private cabs)
Food: 20% (fine dining + room service + curated experiences)
Activities: 12% (private tours, premium experiences, spa)
Emergency: 4% (smaller fraction — large absolute amount)
Local Travel: 3% (private transfers throughout)
Shopping: 2%
Misc: 1%

Minimum viable spend: ₹6,000/person/day
"""

from __future__ import annotations

from decimal import Decimal

from services.budget.domain import BudgetCategory
from services.budget.strategies.base import BudgetStrategy


class LuxuryStrategy(BudgetStrategy):
    """
    Premium-tier allocation for 4-5 star hotels and fine dining.
    Best fit for: luxury travelers, honeymoon trips, high-end groups.
    Budget target: ₹6,000+ per person per day.
    """

    _WEIGHTS: dict[BudgetCategory, Decimal] = {
        BudgetCategory.ACCOMMODATION: Decimal("0.40"),
        BudgetCategory.TRANSPORT:     Decimal("0.18"),
        BudgetCategory.FOOD:          Decimal("0.20"),
        BudgetCategory.ACTIVITIES:    Decimal("0.12"),
        BudgetCategory.EMERGENCY:     Decimal("0.04"),
        BudgetCategory.LOCAL_TRAVEL:  Decimal("0.03"),
        BudgetCategory.SHOPPING:      Decimal("0.02"),
        BudgetCategory.MISC:          Decimal("0.01"),
    }

    def __init__(self) -> None:
        self.validate_weights()

    @property
    def name(self) -> str:
        return "luxury"

    @property
    def description(self) -> str:
        return (
            "Premium-tier allocation for 4-5 star hotels and fine dining. "
            "Emphasises luxury accommodation and premium experiences. "
            "Best for travelers targeting ₹6,000+/person/day."
        )

    @property
    def weights(self) -> dict[BudgetCategory, Decimal]:
        return dict(self._WEIGHTS)

    @property
    def minimum_daily_budget_per_person(self) -> Decimal:
        return Decimal("6000")
