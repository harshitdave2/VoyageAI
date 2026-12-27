"""
ConstraintEngine — Phase 5C.

The engine is the single entry point for building, validating, and merging
constraint sets. It:
  1. Accepts structured domain inputs (trip metadata, budget allocation summary,
     transport recommendation summary, traveler preferences).
  2. Delegates to each of the four builders.
  3. Collects all violations from every builder.
  4. Runs cross-constraint validation checks (impossible budgets, impossible
     schedules, conflicting preferences, transport conflicts, accommodation
     conflicts).
  5. Returns a fully-populated, immutable ConstraintSet.

Design principles:
  - Stateless: safe to instantiate once and call many times.
  - Decoupled from schemas: accepts plain Python values, not Pydantic models.
  - No DB access, no async, no AI calls.
  - Deterministic: same inputs → same ConstraintSet, always.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time
from decimal import Decimal
from typing import Any, Optional

from services.constraints.builders.accommodation import AccommodationConstraintBuilder
from services.constraints.builders.budget import BudgetConstraintBuilder
from services.constraints.builders.preference import PreferenceConstraintBuilder
from services.constraints.builders.transport import TransportConstraintBuilder
from services.constraints.domain import (
    AccommodationConstraint,
    BudgetConstraint,
    ConstraintSet,
    ConstraintSeverity,
    ConstraintViolation,
    MobilityConstraint,
    PreferenceConstraint,
    TimeConstraint,
    TravelConstraint,
    build_constraint_set,
)


# ---------------------------------------------------------------------------
# Structured input types (keep engine decoupled from Pydantic schemas)
# ---------------------------------------------------------------------------

@dataclass
class TripInput:
    """
    Minimal trip metadata the engine needs to build a ConstraintSet.

    origin_city / destination_city — normalised city names
    departure_date                 — date of travel
    num_days                       — total trip length (≥ 1)
    num_travelers                  — head count (≥ 1)
    trip_id                        — optional, for traceability
    """
    origin_city: str
    destination_city: str
    departure_date: date
    num_days: int
    num_travelers: int
    trip_id: Optional[str] = None


@dataclass
class PreferenceInput:
    """
    Flattened preference fields extracted from TravelerPreferences.

    transport_modes      — list of mode strings (e.g. ["train", "flight"])
    dietary              — list of dietary restriction strings (may be empty)
    interests            — list of interest strings (may be empty)
    pace                 — "relaxed" | "moderate" | "packed"
    accommodation_style  — style string (e.g. "mid_range", "luxury")
    seat_class           — optional preferred seat class string
    mobility_notes       — optional free-text accessibility requirements
    direct_only          — hard constraint: no multi-leg journeys
    max_connections      — soft limit on connections (None = unlimited)
    """
    transport_modes: list[str]
    dietary: list[str]
    interests: list[str]
    pace: str
    accommodation_style: str
    seat_class: Optional[str] = None
    mobility_notes: Optional[str] = None
    direct_only: bool = False
    max_connections: Optional[int] = None


@dataclass
class BudgetInput:
    """
    Summary of a BudgetAllocation for the constraint engine.

    All monetary amounts are Decimal (INR).
    is_feasible / feasibility_message — propagated from BudgetAllocator.
    fit_score — optional; used to emit tightness warnings.
    """
    total_budget: Decimal
    transport_budget: Decimal
    accommodation_daily: Optional[Decimal]
    food_daily: Optional[Decimal]
    activities_daily: Optional[Decimal]
    local_travel_daily: Optional[Decimal]
    shopping_budget: Optional[Decimal]
    emergency_reserve: Decimal
    misc_budget: Optional[Decimal]
    is_feasible: bool = True
    feasibility_message: Optional[str] = None
    fit_score: Optional[float] = None
    currency: str = "INR"


@dataclass
class TransportInput:
    """
    Summary of a TransportRecommendation for the constraint engine.

    transport_feasible   — False if no route at all (error-level)
    has_fallback         — True if the recommendation relaxed mode constraints
    selected_mode        — primary mode of the best route (None if no route)
    selected_route_cost  — total cost of the selected route per-person (INR)
    """
    transport_feasible: bool = True
    has_fallback: bool = False
    selected_mode: Optional[str] = None
    selected_route_cost: Optional[Decimal] = None


# ---------------------------------------------------------------------------
# Minimum daily per-person cost constants (used in cross-validation)
# ---------------------------------------------------------------------------

# Absolute minimum daily spend per person to have a viable itinerary.
# Covers the cheapest hostel dorm + basic meals in India.
_MIN_DAILY_PER_PERSON_INR: Decimal = Decimal("500")


# ---------------------------------------------------------------------------
# ConstraintEngine
# ---------------------------------------------------------------------------

class ConstraintEngine:
    """
    Builds, validates, and merges ConstraintSets.

    Usage — build from raw inputs::

        engine = ConstraintEngine()
        constraint_set = engine.build_constraints(
            trip=TripInput(...),
            preferences=PreferenceInput(...),
            budget=BudgetInput(...),
            transport=TransportInput(...),
        )

    Usage — validate an existing set::

        violations = engine.validate_constraints(constraint_set)

    Usage — merge two sets (override wins per sub-constraint)::

        merged = engine.merge_constraints(base, override)
    """

    def __init__(self) -> None:
        self._transport_builder = TransportConstraintBuilder()
        self._budget_builder = BudgetConstraintBuilder()
        self._preference_builder = PreferenceConstraintBuilder()
        self._accommodation_builder = AccommodationConstraintBuilder()

    # ------------------------------------------------------------------
    # build_constraints
    # ------------------------------------------------------------------

    def build_constraints(
        self,
        *,
        trip: TripInput,
        preferences: PreferenceInput,
        budget: BudgetInput,
        transport: Optional[TransportInput] = None,
        metadata: Optional[dict] = None,
    ) -> ConstraintSet:
        """
        Build a complete ConstraintSet from the four structured inputs.

        Steps:
          1. Build TravelConstraint via TransportConstraintBuilder.
          2. Build BudgetConstraint via BudgetConstraintBuilder (from BudgetInput).
          3. Build PreferenceConstraint + MobilityConstraint via
             PreferenceConstraintBuilder.
          4. Build AccommodationConstraint via AccommodationConstraintBuilder.
          5. Run cross-constraint validation.
          6. Build + return the frozen ConstraintSet.

        Args:
            trip:        Trip identity and date/duration fields.
            preferences: Flattened traveler preference fields.
            budget:      Budget allocation summary (from BudgetAllocator output).
            transport:   Optional transport recommendation summary.
            metadata:    Optional dict for provenance / debug info.

        Returns:
            ConstraintSet — fully populated, immutable.
        """
        transport = transport or TransportInput()
        all_violations: list[ConstraintViolation] = []

        # ------------------------------------------------------------------
        # 1. Travel constraint
        # ------------------------------------------------------------------
        travel_constraint, travel_violations = self._transport_builder.build(
            transport_modes=preferences.transport_modes,
            transport_feasible=transport.transport_feasible,
            has_fallback=transport.has_fallback,
            selected_mode=transport.selected_mode,
            selected_route_cost=transport.selected_route_cost,
            transport_budget=budget.transport_budget,
            direct_only=preferences.direct_only,
            max_connections=preferences.max_connections,
        )
        all_violations.extend(travel_violations)

        # ------------------------------------------------------------------
        # 2. Budget constraint (build from BudgetInput directly)
        # ------------------------------------------------------------------
        budget_constraint, budget_violations = self._build_budget_constraint(budget)
        all_violations.extend(budget_violations)

        # ------------------------------------------------------------------
        # 3. Preference + Mobility constraints
        # ------------------------------------------------------------------
        preference_constraint, mobility_constraint, pref_violations = (
            self._preference_builder.build(
                dietary=preferences.dietary,
                interests=preferences.interests,
                pace=preferences.pace,
                seat_class=preferences.seat_class,
                mobility_notes=preferences.mobility_notes,
            )
        )
        all_violations.extend(pref_violations)

        # ------------------------------------------------------------------
        # 4. Accommodation constraint
        # ------------------------------------------------------------------
        accommodation_constraint, accom_violations = self._accommodation_builder.build(
            accommodation_style=preferences.accommodation_style,
            accommodation_daily=budget.accommodation_daily,
            num_travelers=trip.num_travelers,
            mobility=mobility_constraint,
        )
        all_violations.extend(accom_violations)

        # ------------------------------------------------------------------
        # 5. Time constraint (derived from trip fields)
        # ------------------------------------------------------------------
        time_constraint = self._build_time_constraint()

        # ------------------------------------------------------------------
        # 6. Cross-constraint validation
        # ------------------------------------------------------------------
        cross_violations = self._cross_validate(
            trip=trip,
            budget=budget,
            budget_constraint=budget_constraint,
            travel_constraint=travel_constraint,
            accommodation_constraint=accommodation_constraint,
            mobility_constraint=mobility_constraint,
            transport=transport,
        )
        all_violations.extend(cross_violations)

        # ------------------------------------------------------------------
        # 7. Assemble ConstraintSet
        # ------------------------------------------------------------------
        return build_constraint_set(
            trip_id=trip.trip_id,
            origin_city=trip.origin_city,
            destination_city=trip.destination_city,
            departure_date=trip.departure_date,
            num_days=trip.num_days,
            num_travelers=trip.num_travelers,
            time_constraint=time_constraint,
            budget_constraint=budget_constraint,
            mobility_constraint=mobility_constraint,
            preference_constraint=preference_constraint,
            travel_constraint=travel_constraint,
            accommodation_constraint=accommodation_constraint,
            violations=all_violations,
            metadata=metadata or {},
        )

    # ------------------------------------------------------------------
    # validate_constraints
    # ------------------------------------------------------------------

    def validate_constraints(
        self,
        constraint_set: ConstraintSet,
    ) -> list[ConstraintViolation]:
        """
        Re-validate an existing ConstraintSet against cross-constraint rules.

        This does NOT re-run the builders — it only checks the relationships
        between already-built sub-constraints. Useful for validating a
        ConstraintSet received from an external caller or reconstructed from
        storage.

        Returns:
            List of new ConstraintViolations found. Does NOT include violations
            that are already stored on the ConstraintSet.
        """
        return self._run_cross_constraint_checks(constraint_set)

    # ------------------------------------------------------------------
    # merge_constraints
    # ------------------------------------------------------------------

    def merge_constraints(
        self,
        base: ConstraintSet,
        override: ConstraintSet,
    ) -> ConstraintSet:
        """
        Merge two ConstraintSets with override taking precedence per sub-constraint.

        The merged set:
          - Uses override's trip identity (trip_id, cities, date, num_days, travelers).
          - Takes each sub-constraint from override (override wins entirely per type).
          - Combines violations from both sets (base first, then override).
          - Recomputes is_valid / has_warnings from the merged violation list.
          - Sets metadata["merged_from"] to record provenance.

        Args:
            base:     The original ConstraintSet.
            override: The new ConstraintSet whose sub-constraints take precedence.

        Returns:
            A new frozen ConstraintSet representing the merged state.
        """
        merged_violations = list(base.violations) + [
            v for v in override.violations
            if v not in base.violations
        ]

        merged_metadata = {
            **base.metadata,
            **override.metadata,
            "merged_from": [
                base.trip_id,
                override.trip_id,
            ],
        }

        return build_constraint_set(
            trip_id=override.trip_id,
            origin_city=override.origin_city,
            destination_city=override.destination_city,
            departure_date=override.departure_date,
            num_days=override.num_days,
            num_travelers=override.num_travelers,
            time_constraint=override.time_constraint,
            budget_constraint=override.budget_constraint,
            mobility_constraint=override.mobility_constraint,
            preference_constraint=override.preference_constraint,
            travel_constraint=override.travel_constraint,
            accommodation_constraint=override.accommodation_constraint,
            violations=merged_violations,
            metadata=merged_metadata,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_budget_constraint(
        self,
        budget: BudgetInput,
    ) -> tuple[BudgetConstraint, list[ConstraintViolation]]:
        """Build BudgetConstraint directly from BudgetInput (no BudgetAllocation required)."""
        violations: list[ConstraintViolation] = []

        # Propagate infeasibility from the allocator
        if not budget.is_feasible:
            msg = budget.feasibility_message or (
                "Budget allocation is infeasible — total constraints exceed the total budget."
            )
            violations.append(ConstraintViolation(
                constraint_type="BudgetConstraint",
                field="total_budget",
                message=msg,
                severity=ConstraintSeverity.BLOCKER,
                value=str(budget.total_budget),
            ))

        # Emergency reserve below minimum
        _MIN_EMERGENCY: Decimal = Decimal("500")
        if budget.emergency_reserve < _MIN_EMERGENCY:
            violations.append(ConstraintViolation(
                constraint_type="BudgetConstraint",
                field="emergency_reserve",
                message=(
                    f"Emergency reserve ₹{budget.emergency_reserve:,.2f} is below the "
                    f"required minimum of ₹{_MIN_EMERGENCY:,.2f}."
                ),
                severity=ConstraintSeverity.ERROR,
                value=str(budget.emergency_reserve),
                expected=str(_MIN_EMERGENCY),
            ))

        # Negative transport budget
        if budget.transport_budget < Decimal("0"):
            violations.append(ConstraintViolation(
                constraint_type="BudgetConstraint",
                field="transport_budget",
                message=f"Transport budget is negative: ₹{budget.transport_budget:,.2f}.",
                severity=ConstraintSeverity.ERROR,
                value=str(budget.transport_budget),
                expected=">= 0",
            ))

        # Tight fit score warning
        _TIGHT_THRESHOLD = 0.35
        if budget.fit_score is not None and budget.fit_score < _TIGHT_THRESHOLD:
            violations.append(ConstraintViolation(
                constraint_type="BudgetConstraint",
                field="fit_score",
                message=(
                    f"Budget fit score is {budget.fit_score:.2f} — very tight for "
                    "the chosen accommodation style. "
                    "Consider reducing trip duration or switching to backpacker tier."
                ),
                severity=ConstraintSeverity.WARNING,
                value=round(budget.fit_score, 2),
                expected=f">= {_TIGHT_THRESHOLD}",
            ))

        # Zero food daily
        if budget.food_daily is not None and budget.food_daily <= Decimal("0"):
            violations.append(ConstraintViolation(
                constraint_type="BudgetConstraint",
                field="food_daily",
                message="Daily food budget is ₹0 — restaurant options will be severely limited.",
                severity=ConstraintSeverity.INFO,
                value=str(budget.food_daily),
            ))

        # Zero activities daily
        if budget.activities_daily is not None and budget.activities_daily <= Decimal("0"):
            violations.append(ConstraintViolation(
                constraint_type="BudgetConstraint",
                field="activities_daily",
                message="Daily activities budget is ₹0 — paid attractions cannot be included.",
                severity=ConstraintSeverity.INFO,
                value=str(budget.activities_daily),
            ))

        constraint = BudgetConstraint(
            total_budget=budget.total_budget,
            transport_budget=budget.transport_budget,
            accommodation_daily=budget.accommodation_daily,
            food_daily=budget.food_daily,
            activities_daily=budget.activities_daily,
            local_travel_daily=budget.local_travel_daily,
            shopping_budget=budget.shopping_budget,
            emergency_reserve=budget.emergency_reserve,
            misc_budget=budget.misc_budget,
            currency=budget.currency,
        )
        return constraint, violations

    def _build_time_constraint(self) -> TimeConstraint:
        """
        Build a default TimeConstraint.

        Phase 5C does not have user-configurable time windows — those
        are added in later phases when departure time preferences are captured.
        """
        return TimeConstraint(
            avoid_overnight=False,
        )

    def _cross_validate(
        self,
        *,
        trip: TripInput,
        budget: BudgetInput,
        budget_constraint: BudgetConstraint,
        travel_constraint: TravelConstraint,
        accommodation_constraint: AccommodationConstraint,
        mobility_constraint: MobilityConstraint,
        transport: TransportInput,
    ) -> list[ConstraintViolation]:
        """
        Run cross-constraint validation checks during build.

        These checks examine relationships between already-built sub-constraints
        and the raw inputs to detect combinations that are infeasible or risky.
        """
        violations: list[ConstraintViolation] = []

        # 1. Impossible schedule: num_days < 1
        if trip.num_days < 1:
            violations.append(ConstraintViolation(
                constraint_type="ConstraintSet",
                field="num_days",
                message=(
                    f"Trip duration of {trip.num_days} day(s) is impossible. "
                    "A trip must be at least 1 day long."
                ),
                severity=ConstraintSeverity.BLOCKER,
                value=trip.num_days,
                expected=">= 1",
            ))

        # 2. Impossible schedule: departure_date in the past
        from datetime import date as date_type
        today = date_type.today()
        if trip.departure_date < today:
            violations.append(ConstraintViolation(
                constraint_type="ConstraintSet",
                field="departure_date",
                message=(
                    f"Departure date {trip.departure_date} is in the past. "
                    f"Today is {today}."
                ),
                severity=ConstraintSeverity.BLOCKER,
                value=str(trip.departure_date),
                expected=f">= {today}",
            ))

        # 3. Impossible budget: spendable budget < minimum viable daily cost
        spendable = budget_constraint.spendable_budget
        min_required = (
            _MIN_DAILY_PER_PERSON_INR
            * Decimal(trip.num_days)
            * Decimal(trip.num_travelers)
        )
        if spendable < min_required:
            violations.append(ConstraintViolation(
                constraint_type="ConstraintSet",
                field="total_budget",
                message=(
                    f"Spendable budget ₹{spendable:,.2f} is below the minimum viable "
                    f"cost of ₹{min_required:,.2f} "
                    f"(₹{_MIN_DAILY_PER_PERSON_INR}/person/day × "
                    f"{trip.num_days} days × {trip.num_travelers} travelers). "
                    "A viable itinerary cannot be generated."
                ),
                severity=ConstraintSeverity.ERROR,
                value=str(spendable),
                expected=f">= {min_required:,.2f}",
            ))

        # 4. Transport conflict: direct_only=True but selected route has connections
        if (
            travel_constraint.direct_only
            and transport.has_fallback
            and transport.transport_feasible
        ):
            violations.append(ConstraintViolation(
                constraint_type="TravelConstraint",
                field="direct_only",
                message=(
                    "Direct-only was requested but the selected route uses a fallback "
                    "that may include connecting legs. "
                    "Verify that the route is truly direct."
                ),
                severity=ConstraintSeverity.WARNING,
                value=True,
                expected="direct route only",
            ))

        # 5. Accommodation conflict: accessibility required but budget is zero/None
        if (
            mobility_constraint.has_mobility_restrictions
            and accommodation_constraint.max_price_per_night is None
        ):
            violations.append(ConstraintViolation(
                constraint_type="AccommodationConstraint",
                field="max_price_per_night",
                message=(
                    "Accessibility requirements are present but the accommodation budget "
                    "is ₹0 or unallocated. "
                    "Accessible properties typically cost more — please increase the "
                    "accommodation allocation."
                ),
                severity=ConstraintSeverity.ERROR,
                value=None,
                expected="> 0",
            ))

        # 6. Preference conflict: transport budget cannot cover cheapest available mode
        # Warn if no modes are allowed (already a BLOCKER from TransportBuilder) but
        # also if transport_budget is zero and transport is in scope
        if (
            budget_constraint.transport_budget <= Decimal("0")
            and transport.transport_feasible
            and travel_constraint.mode_count > 0
        ):
            violations.append(ConstraintViolation(
                constraint_type="ConstraintSet",
                field="transport_budget",
                message=(
                    "Transport budget is ₹0 but transport routes are available. "
                    "Travelers cannot pay for transport — consider reallocating budget."
                ),
                severity=ConstraintSeverity.WARNING,
                value="0",
                expected="> 0",
            ))

        return violations

    def _run_cross_constraint_checks(
        self,
        cs: ConstraintSet,
    ) -> list[ConstraintViolation]:
        """
        Run cross-constraint checks against an already-built ConstraintSet.

        Used by validate_constraints() to find issues in a reconstructed set.
        """
        violations: list[ConstraintViolation] = []

        # 1. Impossible schedule: num_days
        if cs.num_days < 1:
            violations.append(ConstraintViolation(
                constraint_type="ConstraintSet",
                field="num_days",
                message=(
                    f"Trip duration of {cs.num_days} day(s) is impossible. "
                    "A trip must be at least 1 day long."
                ),
                severity=ConstraintSeverity.BLOCKER,
                value=cs.num_days,
                expected=">= 1",
            ))

        # 2. Impossible schedule: departure_date in past
        from datetime import date as date_type
        today = date_type.today()
        if cs.departure_date < today:
            violations.append(ConstraintViolation(
                constraint_type="ConstraintSet",
                field="departure_date",
                message=(
                    f"Departure date {cs.departure_date} is in the past. "
                    f"Today is {today}."
                ),
                severity=ConstraintSeverity.BLOCKER,
                value=str(cs.departure_date),
                expected=f">= {today}",
            ))

        # 3. Impossible budget: spendable < minimum viable
        spendable = cs.budget_constraint.spendable_budget
        min_required = (
            _MIN_DAILY_PER_PERSON_INR
            * Decimal(cs.num_days)
            * Decimal(cs.num_travelers)
        )
        if spendable < min_required:
            violations.append(ConstraintViolation(
                constraint_type="ConstraintSet",
                field="total_budget",
                message=(
                    f"Spendable budget ₹{spendable:,.2f} is below minimum viable "
                    f"₹{min_required:,.2f}."
                ),
                severity=ConstraintSeverity.ERROR,
                value=str(spendable),
                expected=f">= {min_required:,.2f}",
            ))

        # 4. Accessibility + zero accommodation budget
        if (
            cs.mobility_constraint.has_mobility_restrictions
            and cs.accommodation_constraint.max_price_per_night is None
        ):
            violations.append(ConstraintViolation(
                constraint_type="AccommodationConstraint",
                field="max_price_per_night",
                message=(
                    "Accessibility requirements are present but accommodation budget "
                    "is zero — cannot guarantee accessible properties."
                ),
                severity=ConstraintSeverity.ERROR,
                value=None,
                expected="> 0",
            ))

        # 5. No allowed modes (already caught by builder — mirror here for standalone validate)
        if cs.travel_constraint.mode_count == 0:
            violations.append(ConstraintViolation(
                constraint_type="TravelConstraint",
                field="allowed_modes",
                message=(
                    "No transport modes are allowed. "
                    "At least one mode must be configured."
                ),
                severity=ConstraintSeverity.BLOCKER,
                value=[],
                expected="At least one mode",
            ))

        # 6. Zero transport budget warning (when modes are allowed)
        if (
            cs.budget_constraint.transport_budget <= Decimal("0")
            and cs.travel_constraint.mode_count > 0
        ):
            violations.append(ConstraintViolation(
                constraint_type="ConstraintSet",
                field="transport_budget",
                message=(
                    "Transport budget is ₹0 but transport modes are configured. "
                    "Consider reallocating budget to transport."
                ),
                severity=ConstraintSeverity.WARNING,
                value="0",
                expected="> 0",
            ))

        return violations
