"""
BackpackerStrategy — budget-tier allocation weights.

Designed for solo/group travelers staying in hostels or budget guesthouses,
eating at dhabas and street food stalls, using public transport.

Accommodation dominates: 30% (hostels are relatively cheap but take big share)
Transport: 28% (budget travelers take sleeper trains, long-haul buses)
Food: 20% (street food, dhabas — keeps per-day cost very low)
Emergency: 7% (higher relative reserve since budget is thin)
Activities: 7% (entry fees, guided tours sometimes skipped)
Local Travel: 4% (metro + walking; no taxis)
Shopping: 2%
Misc: 2%

Minimum viable spend: ₹700/person/day
(covers dormitory ₹300 + 3 street meals ₹200 + metro ₹100 + misc ₹100)
"""

from __future__ import annotations

from decimal import Decimal

from services.budget.domain import BudgetCategory
from services.budget.strategies.base import BudgetStrategy


class BackpackerStrategy(BudgetStrategy):
    """
    Ultra-budget allocation for hostel/street-food style travelers.
    Best fit for: solo travelers, gap-year trips, students.
    Budget target: ₹700 – ₹1,500 per person per day.
    """

    _WEIGHTS: dict[BudgetCategory, Decimal] = {
        BudgetCategory.ACCOMMODATION: Decimal("0.30"),
        BudgetCategory.TRANSPORT:     Decimal("0.28"),
        BudgetCategory.FOOD:          Decimal("0.20"),
        BudgetCategory.EMERGENCY:     Decimal("0.07"),
        BudgetCategory.ACTIVITIES:    Decimal("0.07"),
        BudgetCategory.LOCAL_TRAVEL:  Decimal("0.04"),
        BudgetCategory.SHOPPING:      Decimal("0.02"),
        BudgetCategory.MISC:          Decimal("0.02"),
    }

    def __init__(self) -> None:
        self.validate_weights()

    @property
    def name(self) -> str:
        return "backpacker"

    @property
    def description(self) -> str:
        return (
            "Ultra-budget allocation for hostel stays and street food. "
            "Prioritises low-cost accommodation and public transport. "
            "Best for budget travelers targeting ₹700–₹1,500/person/day."
        )

    @property
    def weights(self) -> dict[BudgetCategory, Decimal]:
        return dict(self._WEIGHTS)

    @property
    def minimum_daily_budget_per_person(self) -> Decimal:
        return Decimal("700")
