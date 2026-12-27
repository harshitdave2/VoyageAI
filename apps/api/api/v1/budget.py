"""
Budget API endpoints — Phase 5B.

Endpoints:
  POST /api/v1/budget/allocate    — Compute a new budget allocation
  POST /api/v1/budget/reallocate  — Recompute with category overrides
  POST /api/v1/budget/validate    — Validate an existing allocation

All endpoints are stateless (no DB access). They consume the BudgetService
and return fully deterministic responses for the same inputs.

Future itinerary engine integration:
  - BudgetAllocateResponse.details is the primary interface for Phase 5C+.
  - Each AllocationDetailItem.daily_amount drives per-day itinerary budgeting.
"""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter

from schemas.api.budget_api import (
    AllocationDetailItem,
    BudgetAllocateRequest,
    BudgetAllocateResponse,
    BudgetReallocateRequest,
    BudgetValidateRequest,
    BudgetValidateResponse,
)
from services.budget.allocator import BudgetAllocator
from services.budget.domain import (
    BudgetAllocation,
    BudgetCategory,
    BudgetConstraint,
    BudgetProfile,
)
from services.budget.service import BudgetService

router = APIRouter(tags=["Budget"])


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _build_service() -> BudgetService:
    return BudgetService(allocator=BudgetAllocator())


def _req_to_profile(req: BudgetAllocateRequest) -> BudgetProfile:
    """Convert an allocate request into a BudgetProfile."""
    constraints = [
        BudgetConstraint(
            category=BudgetCategory(c.category),
            fixed_amount=c.fixed_amount,
            min_amount=c.min_amount,
            max_amount=c.max_amount,
            reason=c.reason,
        )
        for c in req.constraints
    ]
    return BudgetProfile(
        total_budget=req.total_budget,
        num_days=req.num_days,
        num_travelers=req.num_travelers,
        accommodation_style=req.accommodation_style,
        city=req.city,
        include_transport=req.include_transport,
        known_transport_cost=req.known_transport_cost,
        constraints=constraints,
        currency=req.currency,
    )


def _allocation_to_response(
    allocation: BudgetAllocation,
    allocator: BudgetAllocator,
) -> BudgetAllocateResponse:
    """Convert a BudgetAllocation domain object to the API response schema."""
    fit_score = allocator.calculate_fit_score(allocation)
    fit_label = allocator.fit_label(fit_score)

    details = [
        AllocationDetailItem(
            category=d.category.value,
            amount=d.amount,
            fraction=d.fraction,
            daily_amount=d.daily_amount,
            reason=d.reason,
        )
        for d in allocation.details.values()
    ]

    return BudgetAllocateResponse(
        strategy_name=allocation.strategy_name,
        total_budget=allocation.profile.total_budget,
        currency=allocation.profile.currency,
        num_days=allocation.profile.num_days,
        num_travelers=allocation.profile.num_travelers,
        is_feasible=allocation.is_feasible,
        feasibility_message=allocation.feasibility_message,
        details=details,
        allocation_notes=allocation.allocation_notes,
        total_allocated=allocation.total_allocated,
        daily_per_person=allocation.profile.budget_per_person_per_day,
        fit_score=fit_score,
        fit_label=fit_label,
    )


# ---------------------------------------------------------------------------
# POST /budget/allocate
# ---------------------------------------------------------------------------

@router.post(
    "/allocate",
    response_model=BudgetAllocateResponse,
    summary="Allocate budget across categories",
    description=(
        "Computes a deterministic budget allocation for all 8 spending categories "
        "(accommodation, transport, food, activities, local_travel, shopping, "
        "emergency, misc).\n\n"
        "The allocation strategy is selected automatically from accommodation_style:\n"
        "- hostel / budget / backpacker → BackpackerStrategy\n"
        "- mid_range / boutique → MidRangeStrategy\n"
        "- luxury / premium → LuxuryStrategy\n\n"
        "Hard constraints (fixed/min/max per category) override strategy weights. "
        "The EMERGENCY reserve is always protected at ≥ ₹500.\n\n"
        "All amounts sum exactly to total_budget."
    ),
)
async def allocate_budget(request: BudgetAllocateRequest) -> BudgetAllocateResponse:
    allocator = BudgetAllocator()
    service = BudgetService(allocator=allocator)
    profile = _req_to_profile(request)
    allocation = service.create_allocation(profile)
    return _allocation_to_response(allocation, allocator)


# ---------------------------------------------------------------------------
# POST /budget/reallocate
# ---------------------------------------------------------------------------

@router.post(
    "/reallocate",
    response_model=BudgetAllocateResponse,
    summary="Reallocate budget with category overrides",
    description=(
        "Recomputes a budget allocation with explicit amounts for one or more "
        "categories. Overridden categories are locked; the remaining budget is "
        "redistributed proportionally across unconstrained categories.\n\n"
        "The EMERGENCY reserve cannot be reduced below ₹500 even if overridden.\n\n"
        "Use this endpoint when the user wants to manually adjust a specific "
        "category (e.g. 'I want to spend ₹15,000 on accommodation') and have "
        "the rest of the budget automatically rebalanced."
    ),
)
async def reallocate_budget(request: BudgetReallocateRequest) -> BudgetAllocateResponse:
    from services.budget.strategies import get_strategy

    allocator = BudgetAllocator()
    service = BudgetService(allocator=allocator)

    # Build a base profile from the request
    base_req = BudgetAllocateRequest(
        total_budget=request.total_budget,
        num_days=request.num_days,
        num_travelers=request.num_travelers,
        accommodation_style=request.accommodation_style,
        city=request.city,
        include_transport=request.include_transport,
        known_transport_cost=request.known_transport_cost,
        constraints=request.constraints,
        currency=request.currency,
    )
    profile = _req_to_profile(base_req)

    # Do initial allocation with the specified strategy
    strategy = get_strategy(request.strategy)
    initial_allocation = allocator.allocate(profile, strategy=strategy)

    # Build overrides dict with BudgetCategory keys
    overrides: dict[BudgetCategory, Decimal] = {
        BudgetCategory(cat): amount
        for cat, amount in request.overrides.items()
    }

    # Reallocate
    new_allocation = service.reallocate(initial_allocation, overrides)
    return _allocation_to_response(new_allocation, allocator)


# ---------------------------------------------------------------------------
# POST /budget/validate
# ---------------------------------------------------------------------------

@router.post(
    "/validate",
    response_model=BudgetValidateResponse,
    summary="Validate a budget allocation",
    description=(
        "Checks an existing allocation (category → amount dict) against:\n"
        "1. Sum consistency: total_allocated must equal total_budget.\n"
        "2. No negative amounts.\n"
        "3. Emergency reserve ≥ ₹500.\n"
        "4. User-specified constraints (min/max/fixed per category).\n\n"
        "Returns is_valid=True and an empty errors list if all checks pass. "
        "Returns is_valid=False and a list of human-readable error messages otherwise."
    ),
)
async def validate_budget(request: BudgetValidateRequest) -> BudgetValidateResponse:
    from services.budget.allocator import _quant

    allocator = BudgetAllocator()
    constraints = [
        BudgetConstraint(
            category=BudgetCategory(c.category),
            fixed_amount=c.fixed_amount,
            min_amount=c.min_amount,
            max_amount=c.max_amount,
            reason=c.reason,
        )
        for c in request.constraints
    ]
    profile = BudgetProfile(
        total_budget=request.total_budget,
        num_days=request.num_days,
        num_travelers=request.num_travelers,
        accommodation_style=request.accommodation_style,
        constraints=constraints,
    )

    # Build a BudgetAllocation from the submitted allocation dict
    from services.budget.domain import AllocationDetail, BudgetAllocation
    from services.budget.strategies import get_strategy

    strategy = allocator.select_strategy(profile)
    num_days = Decimal(request.num_days)
    total = request.total_budget

    details: dict[BudgetCategory, AllocationDetail] = {}
    _fixed_cats = {BudgetCategory.TRANSPORT}

    for cat in BudgetCategory:
        raw_cat = cat.value
        amount = _quant(request.allocation.get(raw_cat, Decimal("0")))
        fraction = _quant(amount / total) if total > Decimal("0") else Decimal("0")
        daily_amount = None if cat in _fixed_cats else _quant(amount / num_days)
        details[cat] = AllocationDetail(
            category=cat,
            amount=amount,
            fraction=fraction,
            daily_amount=daily_amount,
            reason="User-submitted",
        )

    total_allocated = sum((d.amount for d in details.values()), Decimal("0"))
    allocation = BudgetAllocation(
        profile=profile,
        strategy_name=strategy.name,
        details=details,
        is_feasible=True,
        feasibility_message=None,
        allocation_notes=[],
        total_allocated=total_allocated,
    )

    errors = allocator.validate(allocation)

    return BudgetValidateResponse(
        is_valid=len(errors) == 0,
        errors=errors,
        total_budget=request.total_budget,
        total_allocated=total_allocated,
        unallocated=_quant(request.total_budget - total_allocated),
    )
