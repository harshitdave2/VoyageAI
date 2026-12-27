"""Budget strategies package."""

from services.budget.strategies.backpacker import BackpackerStrategy
from services.budget.strategies.base import BudgetStrategy
from services.budget.strategies.luxury import LuxuryStrategy
from services.budget.strategies.mid_range import MidRangeStrategy

__all__ = [
    "BudgetStrategy",
    "BackpackerStrategy",
    "MidRangeStrategy",
    "LuxuryStrategy",
]

# Registry: strategy name → class
STRATEGY_REGISTRY: dict[str, type[BudgetStrategy]] = {
    "backpacker": BackpackerStrategy,
    "mid_range": MidRangeStrategy,
    "luxury": LuxuryStrategy,
}


def get_strategy(name: str) -> BudgetStrategy:
    """
    Instantiate a strategy by name.

    Args:
        name: Strategy identifier. One of: 'backpacker', 'mid_range', 'luxury'.

    Returns:
        Instantiated BudgetStrategy.

    Raises:
        ValueError: If the name is not in the registry.
    """
    cls = STRATEGY_REGISTRY.get(name.lower())
    if cls is None:
        valid = list(STRATEGY_REGISTRY.keys())
        raise ValueError(
            f"Unknown strategy '{name}'. Valid options: {valid}"
        )
    return cls()
