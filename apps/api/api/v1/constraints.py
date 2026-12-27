"""
Constraint Planning API endpoints — Phase 5C.

Endpoints:
  POST /api/v1/constraints/build     — Build a ConstraintSet from trip inputs
  POST /api/v1/constraints/validate  — Validate a ConstraintSet for cross-constraint issues

Both endpoints are stateless (no DB, no auth required).
They consume ConstraintEngine and return deterministic responses for the same inputs.

Integration with upstream phases:
  - Caller runs BudgetAllocator (Phase 5B) and passes the summary as BudgetSummaryInput.
  - Caller optionally runs TransportService (Phase 5A) and passes the summary as
    TransportSummaryInput.
  - This endpoint produces a ConstraintSet that the itinerary engine (Phase 5D+) consumes.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import APIRouter

from schemas.api.constraints_api import (
    AccommodationConstraintItem,
    BudgetConstraintItem,
    ConstraintBuildRequest,
    ConstraintSetResponse,
    ConstraintValidateRequest,
    ConstraintValidateResponse,
    ConstraintViolationItem,
    MobilityConstraintItem,
    PreferenceConstraintItem,
    TimeConstraintItem,
    TravelConstraintItem,
)
from services.constraints.domain import (
    AccommodationConstraint,
    BudgetConstraint,
    ConstraintSet,
    ConstraintViolation,
    MobilityConstraint,
    PreferenceConstraint,
    TimeConstraint,
    TravelConstraint,
    build_constraint_set,
)
from services.constraints.engine import (
    BudgetInput,
    ConstraintEngine,
    PreferenceInput,
    TransportInput,
    TripInput,
)

router = APIRouter(tags=["Constraints"])


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _make_engine() -> ConstraintEngine:
    return ConstraintEngine()


def _violation_item(v: ConstraintViolation) -> ConstraintViolationItem:
    return ConstraintViolationItem(
        constraint_type=v.constraint_type,
        field=v.field,
        message=v.message,
        severity=v.severity.value,
        value=v.value,
        expected=v.expected,
        is_blocking=v.is_blocking,
    )


def _time_item(tc: TimeConstraint) -> TimeConstraintItem:
    def _fmt_time(t) -> str | None:
        return t.strftime("%H:%M") if t is not None else None

    return TimeConstraintItem(
        departure_earliest=_fmt_time(tc.departure_earliest),
        departure_latest=_fmt_time(tc.departure_latest),
        arrival_latest=_fmt_time(tc.arrival_latest),
        avoid_overnight=tc.avoid_overnight,
        max_duration_minutes=tc.max_duration_minutes,
        preferred_departure=_fmt_time(tc.preferred_departure),
    )


def _budget_item(bc: BudgetConstraint) -> BudgetConstraintItem:
    return BudgetConstraintItem(
        total_budget=bc.total_budget,
        transport_budget=bc.transport_budget,
        accommodation_daily=bc.accommodation_daily,
        food_daily=bc.food_daily,
        activities_daily=bc.activities_daily,
        local_travel_daily=bc.local_travel_daily,
        shopping_budget=bc.shopping_budget,
        emergency_reserve=bc.emergency_reserve,
        misc_budget=bc.misc_budget,
        currency=bc.currency,
        spendable_budget=bc.spendable_budget,
    )


def _mobility_item(mc: MobilityConstraint) -> MobilityConstraintItem:
    return MobilityConstraintItem(
        requires_wheelchair_access=mc.requires_wheelchair_access,
        requires_elevator=mc.requires_elevator,
        requires_ground_floor=mc.requires_ground_floor,
        max_walking_minutes=mc.max_walking_minutes,
        avoids_stairs=mc.avoids_stairs,
        notes=mc.notes,
        has_mobility_restrictions=mc.has_mobility_restrictions,
    )


def _preference_item(pc: PreferenceConstraint) -> PreferenceConstraintItem:
    return PreferenceConstraintItem(
        dietary_restrictions=list(pc.dietary_restrictions),
        interests=list(pc.interests),
        pace=pc.pace,
        seat_class_preference=pc.seat_class_preference,
        activities_per_day=pc.activities_per_day,
        is_vegetarian_or_stricter=pc.is_vegetarian_or_stricter,
        requires_halal=pc.requires_halal,
    )


def _travel_item(tc: TravelConstraint) -> TravelConstraintItem:
    return TravelConstraintItem(
        allowed_modes=list(tc.allowed_modes),
        preferred_modes=list(tc.preferred_modes),
        direct_only=tc.direct_only,
        max_connections=tc.max_connections,
        allows_flight=tc.allows_flight,
        allows_train=tc.allows_train,
        allows_bus=tc.allows_bus,
        mode_count=tc.mode_count,
    )


def _accommodation_item(ac: AccommodationConstraint) -> AccommodationConstraintItem:
    return AccommodationConstraintItem(
        style=ac.style,
        min_rating=ac.min_rating,
        max_price_per_night=ac.max_price_per_night,
        requires_accessibility=ac.requires_accessibility,
        is_budget_tier=ac.is_budget_tier,
        is_luxury_tier=ac.is_luxury_tier,
    )


def _constraint_set_to_response(cs: ConstraintSet) -> ConstraintSetResponse:
    return ConstraintSetResponse(
        trip_id=cs.trip_id,
        origin_city=cs.origin_city,
        destination_city=cs.destination_city,
        departure_date=cs.departure_date,
        num_days=cs.num_days,
        num_travelers=cs.num_travelers,
        time_constraint=_time_item(cs.time_constraint),
        budget_constraint=_budget_item(cs.budget_constraint),
        mobility_constraint=_mobility_item(cs.mobility_constraint),
        preference_constraint=_preference_item(cs.preference_constraint),
        travel_constraint=_travel_item(cs.travel_constraint),
        accommodation_constraint=_accommodation_item(cs.accommodation_constraint),
        is_valid=cs.is_valid,
        has_warnings=cs.has_warnings,
        violations=[_violation_item(v) for v in cs.violations],
        violation_count=cs.violation_count,
        summary=cs.summary,
    )


def _request_to_engine_inputs(
    req: ConstraintBuildRequest,
) -> tuple[TripInput, PreferenceInput, BudgetInput, TransportInput]:
    """Convert API request schema into engine input objects."""
    trip = TripInput(
        trip_id=req.trip_id,
        origin_city=req.origin_city,
        destination_city=req.destination_city,
        departure_date=req.departure_date,
        num_days=req.num_days,
        num_travelers=req.num_travelers,
    )

    prefs = PreferenceInput(
        transport_modes=req.preferences.transport_modes,
        dietary=req.preferences.dietary,
        interests=req.preferences.interests,
        pace=req.preferences.pace,
        accommodation_style=req.preferences.accommodation_style,
        seat_class=req.preferences.seat_class,
        mobility_notes=req.preferences.mobility_notes,
        direct_only=req.preferences.direct_only,
        max_connections=req.preferences.max_connections,
    )

    budget = BudgetInput(
        total_budget=req.budget.total_budget,
        transport_budget=req.budget.transport_budget,
        accommodation_daily=req.budget.accommodation_daily,
        food_daily=req.budget.food_daily,
        activities_daily=req.budget.activities_daily,
        local_travel_daily=req.budget.local_travel_daily,
        shopping_budget=req.budget.shopping_budget,
        emergency_reserve=req.budget.emergency_reserve,
        misc_budget=req.budget.misc_budget,
        is_feasible=req.budget.is_feasible,
        feasibility_message=req.budget.feasibility_message,
        fit_score=req.budget.fit_score,
        currency=req.budget.currency,
    )

    transport = TransportInput()
    if req.transport is not None:
        transport = TransportInput(
            transport_feasible=req.transport.transport_feasible,
            has_fallback=req.transport.has_fallback,
            selected_mode=req.transport.selected_mode,
            selected_route_cost=req.transport.selected_route_cost,
        )

    return trip, prefs, budget, transport


# ---------------------------------------------------------------------------
# POST /constraints/build
# ---------------------------------------------------------------------------

@router.post(
    "/build",
    response_model=ConstraintSetResponse,
    summary="Build a ConstraintSet from trip inputs",
    description=(
        "Transforms a trip request, traveler preferences, budget allocation, "
        "and optional transport recommendation into a unified ConstraintSet.\n\n"
        "The ConstraintSet is the source of truth for itinerary generation:\n"
        "- `is_valid=True` means itinerary generation can proceed.\n"
        "- `is_valid=False` means one or more ERROR or BLOCKER violations exist.\n"
        "- Violations list explains all issues found (infeasible budget, "
        "  impossible schedule, conflicting preferences, transport conflicts, "
        "  accommodation conflicts).\n\n"
        "**Caller workflow:**\n"
        "1. Run `POST /budget/allocate` to get budget breakdown.\n"
        "2. Optionally run `POST /transport/search` to get transport recommendation.\n"
        "3. Call this endpoint with both summaries.\n"
        "4. Check `is_valid` before proceeding to itinerary generation."
    ),
)
async def build_constraints(
    request: ConstraintBuildRequest,
) -> ConstraintSetResponse:
    engine = _make_engine()
    trip, prefs, budget, transport = _request_to_engine_inputs(request)
    cs = engine.build_constraints(
        trip=trip,
        preferences=prefs,
        budget=budget,
        transport=transport,
    )
    return _constraint_set_to_response(cs)


# ---------------------------------------------------------------------------
# POST /constraints/validate
# ---------------------------------------------------------------------------

@router.post(
    "/validate",
    response_model=ConstraintValidateResponse,
    summary="Validate a ConstraintSet for cross-constraint issues",
    description=(
        "Validates a reconstructed ConstraintSet against cross-constraint "
        "consistency rules. Useful for checking a ConstraintSet received from "
        "an external source or reconstructed from storage.\n\n"
        "Checks performed:\n"
        "- Impossible schedule (past date, zero days)\n"
        "- Impossible budget (spendable < minimum viable cost)\n"
        "- Accessibility requires accommodation budget > 0\n"
        "- Zero transport budget when modes are configured\n"
        "- No transport modes allowed (BLOCKER)\n\n"
        "Returns `is_valid=True` and empty `violations` if all checks pass."
    ),
)
async def validate_constraints(
    request: ConstraintValidateRequest,
) -> ConstraintValidateResponse:
    from services.constraints.domain import (
        ConstraintSeverity,
        _compute_has_warnings,
        _compute_is_valid,
    )

    # Reconstruct a minimal ConstraintSet from the validate request
    from services.constraints.domain import TimeConstraint

    bc = BudgetConstraint(
        total_budget=request.total_budget,
        transport_budget=request.transport_budget,
        accommodation_daily=request.accommodation_daily,
        food_daily=None,
        activities_daily=None,
        local_travel_daily=None,
        shopping_budget=None,
        emergency_reserve=request.emergency_reserve,
        misc_budget=None,
    )
    mc = MobilityConstraint(
        requires_wheelchair_access=request.requires_wheelchair_access,
        requires_elevator=request.requires_elevator,
        requires_ground_floor=request.requires_ground_floor,
    )
    tc = TravelConstraint(
        allowed_modes=tuple(m.lower() for m in request.allowed_modes),
        preferred_modes=tuple(m.lower() for m in request.allowed_modes),
        direct_only=request.direct_only,
    )
    ac = AccommodationConstraint(
        style="mid_range",
        min_rating=2.5,
        max_price_per_night=request.max_price_per_night,
        requires_accessibility=mc.has_mobility_restrictions,
    )
    pc = PreferenceConstraint(
        dietary_restrictions=(),
        interests=(),
        pace="moderate",
    )

    cs = build_constraint_set(
        trip_id=request.trip_id,
        origin_city=request.origin_city,
        destination_city=request.destination_city,
        departure_date=request.departure_date,
        num_days=request.num_days,
        num_travelers=request.num_travelers,
        time_constraint=TimeConstraint(),
        budget_constraint=bc,
        mobility_constraint=mc,
        preference_constraint=pc,
        travel_constraint=tc,
        accommodation_constraint=ac,
        violations=[],
    )

    engine = _make_engine()
    new_violations = engine.validate_constraints(cs)

    is_valid = _compute_is_valid(new_violations)
    has_warnings = _compute_has_warnings(new_violations)

    if not is_valid:
        n_block = sum(1 for v in new_violations if v.severity.value == "blocker")
        n_err = sum(1 for v in new_violations if v.severity.value == "error")
        parts = []
        if n_block:
            parts.append(f"{n_block} blocker(s)")
        if n_err:
            parts.append(f"{n_err} error(s)")
        summary = f"INVALID — {', '.join(parts)}."
    elif has_warnings:
        n_warn = sum(1 for v in new_violations if v.severity.value == "warning")
        summary = f"Valid with {n_warn} warning(s)."
    else:
        summary = "Valid — no violations."

    return ConstraintValidateResponse(
        is_valid=is_valid,
        has_warnings=has_warnings,
        violations=[_violation_item(v) for v in new_violations],
        violation_count=len(new_violations),
        summary=summary,
    )
