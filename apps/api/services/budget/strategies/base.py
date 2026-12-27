"""BudgetStrategy abstract base class."""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Optional

from services.budget.domain import BudgetCategory


class BudgetStrategy(ABC):
    """
    Abstract base for allocation strategies.

    A strategy defines the fractional weights for each of the 8 budget
    categories. Weights must sum to exactly Decimal("1.00").

    The BudgetAllocator uses a strategy's weights as the starting point,
    then applies hard user constraints on top.

    Subclasses must:
      1. Set a descriptive `name` attribute.
      2. Implement `weights` returning a dict[BudgetCategory, Decimal] that
         sums to Decimal("1.00").
      3. Implement `minimum_daily_budget_per_person` returning the minimum
         viable per-person-per-day spend for this tier.

    Strategies may also override `description` for display in the API.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Short strategy identifier. e.g. 'backpacker'"""

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description of this strategy."""

    @property
    @abstractmethod
    def weights(self) -> dict[BudgetCategory, Decimal]:
        """
        Fractional allocation weights per category.
        Must sum to exactly Decimal("1.00").
        Keys must cover ALL 8 BudgetCategory members.
        """

    @property
    @abstractmethod
    def minimum_daily_budget_per_person(self) -> Decimal:
        """
        Minimum viable daily spend per person for this tier (INR).
        Used to determine feasibility and suggest alternatives.
        """

    @property
    def emergency_fraction(self) -> Decimal:
        """The emergency reserve fraction (defaults to weights[EMERGENCY])."""
        return self.weights.get(BudgetCategory.EMERGENCY, Decimal("0.05"))

    def validate_weights(self) -> None:
        """Assert weights are valid. Called at construction time."""
        total = sum(self.weights.values())
        if abs(total - Decimal("1.00")) > Decimal("0.001"):
            raise AssertionError(
                f"Strategy '{self.name}' weights sum to {total}, expected 1.00"
            )
        missing = set(BudgetCategory) - set(self.weights.keys())
        if missing:
            raise AssertionError(
                f"Strategy '{self.name}' missing weights for: {missing}"
            )
