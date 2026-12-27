"""Budget domain package — allocation engine."""

from services.budget.domain import (  # noqa: F401
    AllocationDetail,
    BudgetAllocation,
    BudgetCategory,
    BudgetConstraint,
    BudgetProfile,
    BudgetRecommendation,
    CATEGORY_LABELS,
)
from services.budget.allocator import BudgetAllocator  # noqa: F401
from services.budget.service import BudgetService  # noqa: F401
from services.budget.strategies import (  # noqa: F401
    BackpackerStrategy,
    BudgetStrategy,
    LuxuryStrategy,
    MidRangeStrategy,
    STRATEGY_REGISTRY,
    get_strategy,
)
