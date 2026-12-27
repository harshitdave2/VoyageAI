"""
Unit tests for ConstraintEngine — Phase 5C.

Covers:
  build_constraints():
    - Happy path produces valid ConstraintSet
    - All six sub-constraints present and populated
    - Infeasible budget → BLOCKER violation in output
    - No transport modes → BLOCKER
    - Transport infeasible → ERROR
    - No transport argument → defaults used (no crash)
    - Cross-validation: impossible budget (spendable too low)
    - Cross-validation: past departure_date → BLOCKER
    - Cross-validation: num_days < 1 → BLOCKER
    - Cross-validation: transport conflict (direct_only + fallback)
    - Cross-validation: accessibility + zero accommodation budget → ERROR
    - Cross-validation: zero transport budget warning

  validate_constraints():
    - Clean ConstraintSet → no additional violations
    - Past departure date adds BLOCKER
    - Impossible budget adds ERROR
    - Zero accommodation + accessibility adds ERROR
    - Zero transport budget adds WARNING
    - No allowed modes adds BLOCKER

  merge_constraints():
    - Override sub-constraints win per type
    - Violations merged (base first, override appended, no dups)
    - Trip identity from override
    - metadata["merged_from"] recorded
    - is_valid recomputed from merged violations
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from services.constraints.engine import (
    BudgetInput,
    ConstraintEngine,
    PreferenceInput,
    TransportInput,
    TripInput,
)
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
# Fixtures / Helpers
# ---------------------------------------------------------------------------

FUTURE_DATE = date.today() + timedelta(days=30)
PAST_DATE = date.today() - timedelta(days=1)


def make_trip(
    origin: str = "Mumbai",
    destination: str = "Goa",
    departure_date: date | None = None,
    num_days: int = 5,
    num_travelers: int = 2,
    trip_id: str | None = "trip-001",
) -> TripInput:
    return TripInput(
        origin_city=origin,
        destination_city=destination,
        departure_date=departure_date or FUTURE_DATE,
        num_days=num_days,
        num_travelers=num_travelers,
        trip_id=trip_id,
    )


def make_prefs(
    transport_modes: list[str] | None = None,
    dietary: list[str] | None = None,
    interests: list[str] | None = None,
    pace: str = "moderate",
    accommodation_style: str = "mid_range",
    mobility_notes: str | None = None,
    direct_only: bool = False,
    _no_modes: bool = False,
) -> PreferenceInput:
    return PreferenceInput(
        transport_modes=[] if _no_modes else (transport_modes if transport_modes is not None else ["train", "bus"]),
        dietary=dietary or [],
        interests=interests if interests is not None else ["heritage"],
        pace=pace,
        accommodation_style=accommodation_style,
        mobility_notes=mobility_notes,
        direct_only=direct_only,
    )


def make_budget(
    total_budget: float = 50_000,
    transport_budget: float = 5_000,
    accommodation_daily: float | None = 5_000,
    food_daily: float = 2_000,
    activities_daily: float = 1_000,
    local_travel_daily: float = 500,
    shopping_budget: float = 2_000,
    emergency_reserve: float = 2_500,
    misc_budget: float = 1_000,
    is_feasible: bool = True,
    feasibility_message: str | None = None,
    fit_score: float | None = None,
) -> BudgetInput:
    return BudgetInput(
        total_budget=Decimal(str(total_budget)),
        transport_budget=Decimal(str(transport_budget)),
        accommodation_daily=Decimal(str(accommodation_daily)) if accommodation_daily is not None else None,
        food_daily=Decimal(str(food_daily)),
        activities_daily=Decimal(str(activities_daily)),
        local_travel_daily=Decimal(str(local_travel_daily)),
        shopping_budget=Decimal(str(shopping_budget)),
        emergency_reserve=Decimal(str(emergency_reserve)),
        misc_budget=Decimal(str(misc_budget)),
        is_feasible=is_feasible,
        feasibility_message=feasibility_message,
        fit_score=fit_score,
    )


def make_transport(
    transport_feasible: bool = True,
    has_fallback: bool = False,
    selected_mode: str | None = "train",
    selected_route_cost: float | None = None,
) -> TransportInput:
    return TransportInput(
        transport_feasible=transport_feasible,
        has_fallback=has_fallback,
        selected_mode=selected_mode,
        selected_route_cost=(
            Decimal(str(selected_route_cost)) if selected_route_cost else None
        ),
    )


@pytest.fixture
def engine() -> ConstraintEngine:
    return ConstraintEngine()


def _make_minimal_cs(
    violations: list[ConstraintViolation] | None = None,
    departure_date: date | None = None,
    num_days: int = 5,
    num_travelers: int = 2,
    total_budget: Decimal | None = None,
    emergency_reserve: Decimal | None = None,
    allowed_modes: tuple[str, ...] = ("train",),
    max_price_per_night: Decimal | None = Decimal("1500"),
    requires_wheelchair: bool = False,
    transport_budget: Decimal | None = None,
    zero_transport_budget: bool = False,
) -> ConstraintSet:
    """Build a minimal ConstraintSet for validate_constraints() tests."""
    total = total_budget if total_budget is not None else Decimal("50000")
    reserve = emergency_reserve if emergency_reserve is not None else Decimal("2500")
    transport = Decimal("0") if zero_transport_budget else (transport_budget if transport_budget is not None else Decimal("5000"))
    bc = BudgetConstraint(
        total_budget=total,
        transport_budget=transport,
        accommodation_daily=Decimal("5000"),
        food_daily=Decimal("2000"),
        activities_daily=Decimal("1000"),
        local_travel_daily=Decimal("500"),
        shopping_budget=Decimal("2000"),
        emergency_reserve=reserve,
        misc_budget=Decimal("1000"),
    )
    mc = MobilityConstraint(requires_wheelchair_access=requires_wheelchair)
    tc = TravelConstraint(allowed_modes=allowed_modes, preferred_modes=allowed_modes)
    ac = AccommodationConstraint(
        style="mid_range",
        min_rating=2.5,
        max_price_per_night=max_price_per_night,
        requires_accessibility=requires_wheelchair,
    )
    pc = PreferenceConstraint(
        dietary_restrictions=(), interests=("heritage",), pace="moderate"
    )
    return build_constraint_set(
        trip_id="test",
        origin_city="Mumbai",
        destination_city="Goa",
        departure_date=departure_date or FUTURE_DATE,
        num_days=num_days,
        num_travelers=num_travelers,
        time_constraint=TimeConstraint(),
        budget_constraint=bc,
        mobility_constraint=mc,
        preference_constraint=pc,
        travel_constraint=tc,
        accommodation_constraint=ac,
        violations=violations or [],
    )


# ---------------------------------------------------------------------------
# build_constraints — happy path
# ---------------------------------------------------------------------------

class TestBuildConstraintsHappyPath:
    def test_returns_constraint_set(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(),
            preferences=make_prefs(),
            budget=make_budget(),
            transport=make_transport(),
        )
        assert isinstance(cs, ConstraintSet)

    def test_valid_result_no_blockers_or_errors(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(),
            preferences=make_prefs(),
            budget=make_budget(),
            transport=make_transport(),
        )
        blocking = [v for v in cs.violations if v.is_blocking]
        assert blocking == []

    def test_is_valid_true(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(),
            preferences=make_prefs(),
            budget=make_budget(),
            transport=make_transport(),
        )
        assert cs.is_valid is True

    def test_trip_identity_preserved(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(origin="Delhi", destination="Agra", num_days=2),
            preferences=make_prefs(),
            budget=make_budget(),
        )
        assert cs.origin_city == "Delhi"
        assert cs.destination_city == "Agra"
        assert cs.num_days == 2

    def test_trip_id_preserved(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(trip_id="abc-123"),
            preferences=make_prefs(),
            budget=make_budget(),
        )
        assert cs.trip_id == "abc-123"

    def test_all_six_sub_constraints_present(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(),
            preferences=make_prefs(),
            budget=make_budget(),
            transport=make_transport(),
        )
        assert cs.time_constraint is not None
        assert cs.budget_constraint is not None
        assert cs.mobility_constraint is not None
        assert cs.preference_constraint is not None
        assert cs.travel_constraint is not None
        assert cs.accommodation_constraint is not None

    def test_no_transport_arg_uses_defaults(self, engine):
        """Omitting transport= should not crash and use default TransportInput."""
        cs = engine.build_constraints(
            trip=make_trip(),
            preferences=make_prefs(),
            budget=make_budget(),
        )
        assert isinstance(cs, ConstraintSet)

    def test_metadata_stored(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(),
            preferences=make_prefs(),
            budget=make_budget(),
            metadata={"phase": "5C", "build_version": "1"},
        )
        assert cs.metadata["phase"] == "5C"

    def test_deterministic_same_output(self, engine):
        trip = make_trip()
        prefs = make_prefs()
        budget = make_budget()
        transport = make_transport()
        cs1 = engine.build_constraints(trip=trip, preferences=prefs, budget=budget, transport=transport)
        cs2 = engine.build_constraints(trip=trip, preferences=prefs, budget=budget, transport=transport)
        assert cs1.is_valid == cs2.is_valid
        assert cs1.violation_count == cs2.violation_count


# ---------------------------------------------------------------------------
# build_constraints — violation propagation from builders
# ---------------------------------------------------------------------------

class TestBuildConstraintsViolations:
    def test_infeasible_budget_produces_blocker(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(),
            preferences=make_prefs(),
            budget=make_budget(is_feasible=False, feasibility_message="Too tight"),
            transport=make_transport(),
        )
        assert cs.is_valid is False
        assert cs.blocker_count >= 1

    def test_no_transport_modes_produces_blocker(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(),
            preferences=make_prefs(_no_modes=True),
            budget=make_budget(),
        )
        assert cs.is_valid is False
        blockers = [v for v in cs.violations if v.severity == ConstraintSeverity.BLOCKER]
        assert any("allowed_modes" in b.field for b in blockers)

    def test_infeasible_transport_produces_error(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(),
            preferences=make_prefs(),
            budget=make_budget(),
            transport=make_transport(transport_feasible=False),
        )
        assert cs.is_valid is False
        errors = [v for v in cs.violations if v.severity == ConstraintSeverity.ERROR]
        assert any("transport_feasible" in e.field for e in errors)

    def test_single_mode_produces_info(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(),
            preferences=make_prefs(transport_modes=["train"]),
            budget=make_budget(),
            transport=make_transport(transport_feasible=True),
        )
        infos = [v for v in cs.violations if v.severity == ConstraintSeverity.INFO]
        assert any("allowed_modes" in i.field for i in infos)

    def test_mobility_notes_extract_wheelchair(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(),
            preferences=make_prefs(mobility_notes="Wheelchair user"),
            budget=make_budget(),
        )
        assert cs.mobility_constraint.requires_wheelchair_access is True


# ---------------------------------------------------------------------------
# build_constraints — cross-constraint validation
# ---------------------------------------------------------------------------

class TestBuildConstraintsCrossValidation:
    def test_past_departure_date_is_blocker(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(departure_date=PAST_DATE),
            preferences=make_prefs(),
            budget=make_budget(),
        )
        assert cs.is_valid is False
        blockers = [v for v in cs.violations if v.severity == ConstraintSeverity.BLOCKER]
        assert any("departure_date" in b.field for b in blockers)

    def test_zero_num_days_is_blocker(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(num_days=0),
            preferences=make_prefs(),
            budget=make_budget(),
        )
        assert cs.is_valid is False
        blockers = [v for v in cs.violations if v.severity == ConstraintSeverity.BLOCKER]
        assert any("num_days" in b.field for b in blockers)

    def test_impossible_budget_produces_error(self, engine):
        """₹100 budget / 5 days / 2 travelers = ₹10/person/day < ₹500 minimum."""
        cs = engine.build_constraints(
            trip=make_trip(num_days=5, num_travelers=2),
            preferences=make_prefs(),
            budget=make_budget(total_budget=1000, emergency_reserve=500),
        )
        # spendable = 500; min_required = 500*5*2 = 5000
        assert cs.is_valid is False
        errors = [v for v in cs.violations if v.severity == ConstraintSeverity.ERROR]
        assert any("total_budget" in e.field for e in errors)

    def test_direct_only_fallback_conflict_produces_warning(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(),
            preferences=make_prefs(direct_only=True),
            budget=make_budget(),
            transport=make_transport(has_fallback=True, transport_feasible=True),
        )
        warnings = [v for v in cs.violations if v.severity == ConstraintSeverity.WARNING]
        assert any("direct_only" in w.field for w in warnings)

    def test_accessibility_zero_accommodation_budget_is_error(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(),
            preferences=make_prefs(mobility_notes="Wheelchair user"),
            budget=make_budget(accommodation_daily=0),
        )
        assert cs.is_valid is False
        errors = [v for v in cs.violations if v.severity == ConstraintSeverity.ERROR]
        assert any("max_price_per_night" in e.field for e in errors)

    def test_zero_transport_budget_with_modes_is_warning(self, engine):
        cs = engine.build_constraints(
            trip=make_trip(),
            preferences=make_prefs(transport_modes=["train"]),
            budget=make_budget(transport_budget=0),
            transport=make_transport(transport_feasible=True),
        )
        warnings = [v for v in cs.violations if v.severity == ConstraintSeverity.WARNING]
        assert any("transport_budget" in w.field for w in warnings)


# ---------------------------------------------------------------------------
# validate_constraints
# ---------------------------------------------------------------------------

class TestValidateConstraints:
    def test_clean_set_no_new_violations(self, engine):
        cs = _make_minimal_cs()
        new_violations = engine.validate_constraints(cs)
        # Should have no BLOCKER or ERROR in a clean set
        blocking = [v for v in new_violations if v.is_blocking]
        assert blocking == []

    def test_past_departure_date_adds_blocker(self, engine):
        cs = _make_minimal_cs(departure_date=PAST_DATE)
        new_violations = engine.validate_constraints(cs)
        blockers = [v for v in new_violations if v.severity == ConstraintSeverity.BLOCKER]
        assert any("departure_date" in b.field for b in blockers)

    def test_impossible_budget_adds_error(self, engine):
        """total=1000, reserve=500 → spendable=500 < min_required=500*5*2=5000"""
        cs = _make_minimal_cs(
            total_budget=Decimal("1000"),
            emergency_reserve=Decimal("500"),
            num_days=5,
            num_travelers=2,
        )
        new_violations = engine.validate_constraints(cs)
        errors = [v for v in new_violations if v.severity == ConstraintSeverity.ERROR]
        assert any("total_budget" in e.field for e in errors)

    def test_accessibility_zero_accommodation_adds_error(self, engine):
        cs = _make_minimal_cs(
            requires_wheelchair=True,
            max_price_per_night=None,
        )
        new_violations = engine.validate_constraints(cs)
        errors = [v for v in new_violations if v.severity == ConstraintSeverity.ERROR]
        assert any("max_price_per_night" in e.field for e in errors)

    def test_zero_transport_budget_adds_warning(self, engine):
        cs = _make_minimal_cs(zero_transport_budget=True)
        new_violations = engine.validate_constraints(cs)
        warnings = [v for v in new_violations if v.severity == ConstraintSeverity.WARNING]
        assert any("transport_budget" in w.field for w in warnings)

    def test_no_allowed_modes_adds_blocker(self, engine):
        cs = _make_minimal_cs(allowed_modes=())
        new_violations = engine.validate_constraints(cs)
        blockers = [v for v in new_violations if v.severity == ConstraintSeverity.BLOCKER]
        assert any("allowed_modes" in b.field for b in blockers)

    def test_returns_list(self, engine):
        cs = _make_minimal_cs()
        result = engine.validate_constraints(cs)
        assert isinstance(result, list)

    def test_does_not_modify_original_set(self, engine):
        cs = _make_minimal_cs()
        original_count = cs.violation_count
        engine.validate_constraints(cs)
        assert cs.violation_count == original_count


# ---------------------------------------------------------------------------
# merge_constraints
# ---------------------------------------------------------------------------

class TestMergeConstraints:
    def test_override_trip_identity_wins(self, engine):
        base = _make_minimal_cs()
        override = _make_minimal_cs()
        # Rebuild override with different identity
        from services.constraints.domain import TravelConstraint
        override_bc = BudgetConstraint(
            total_budget=Decimal("80000"),
            transport_budget=Decimal("8000"),
            accommodation_daily=Decimal("8000"),
            food_daily=Decimal("3000"),
            activities_daily=Decimal("2000"),
            local_travel_daily=Decimal("1000"),
            shopping_budget=Decimal("3000"),
            emergency_reserve=Decimal("3000"),
            misc_budget=Decimal("2000"),
        )
        override_cs = build_constraint_set(
            trip_id="override-id",
            origin_city="Delhi",
            destination_city="Jaipur",
            departure_date=FUTURE_DATE,
            num_days=3,
            num_travelers=1,
            time_constraint=TimeConstraint(),
            budget_constraint=override_bc,
            mobility_constraint=MobilityConstraint(),
            preference_constraint=PreferenceConstraint(
                dietary_restrictions=(), interests=(), pace="relaxed"
            ),
            travel_constraint=TravelConstraint(
                allowed_modes=("flight",), preferred_modes=("flight",)
            ),
            accommodation_constraint=AccommodationConstraint(
                style="luxury", min_rating=4.0, max_price_per_night=Decimal("8000")
            ),
            violations=[],
        )

        merged = engine.merge_constraints(base, override_cs)
        assert merged.trip_id == "override-id"
        assert merged.origin_city == "Delhi"
        assert merged.destination_city == "Jaipur"
        assert merged.num_days == 3

    def test_override_sub_constraints_win(self, engine):
        base = _make_minimal_cs()
        override_bc = BudgetConstraint(
            total_budget=Decimal("100000"),
            transport_budget=Decimal("10000"),
            accommodation_daily=Decimal("10000"),
            food_daily=Decimal("5000"),
            activities_daily=Decimal("3000"),
            local_travel_daily=Decimal("1000"),
            shopping_budget=Decimal("5000"),
            emergency_reserve=Decimal("5000"),
            misc_budget=Decimal("1000"),
        )
        override_cs = build_constraint_set(
            trip_id="ovr",
            origin_city="Kolkata",
            destination_city="Darjeeling",
            departure_date=FUTURE_DATE,
            num_days=4,
            num_travelers=3,
            time_constraint=TimeConstraint(),
            budget_constraint=override_bc,
            mobility_constraint=MobilityConstraint(),
            preference_constraint=PreferenceConstraint(
                dietary_restrictions=(), interests=(), pace="packed"
            ),
            travel_constraint=TravelConstraint(
                allowed_modes=("bus",), preferred_modes=("bus",)
            ),
            accommodation_constraint=AccommodationConstraint(
                style="backpacker", min_rating=0.0, max_price_per_night=Decimal("300")
            ),
            violations=[],
        )
        merged = engine.merge_constraints(base, override_cs)
        assert merged.budget_constraint.total_budget == Decimal("100000")
        assert merged.accommodation_constraint.style == "backpacker"
        assert merged.preference_constraint.pace == "packed"

    def test_violations_from_both_merged(self, engine):
        base_v = ConstraintViolation(
            constraint_type="X", field="a", message="base", severity=ConstraintSeverity.INFO
        )
        override_v = ConstraintViolation(
            constraint_type="Y", field="b", message="override", severity=ConstraintSeverity.WARNING
        )
        base = _make_minimal_cs(violations=[base_v])
        override_cs = build_constraint_set(
            trip_id="ovr",
            origin_city="Kolkata",
            destination_city="Darjeeling",
            departure_date=FUTURE_DATE,
            num_days=4,
            num_travelers=2,
            time_constraint=TimeConstraint(),
            budget_constraint=base.budget_constraint,
            mobility_constraint=MobilityConstraint(),
            preference_constraint=PreferenceConstraint(
                dietary_restrictions=(), interests=(), pace="moderate"
            ),
            travel_constraint=TravelConstraint(
                allowed_modes=("train",), preferred_modes=("train",)
            ),
            accommodation_constraint=AccommodationConstraint(
                style="mid_range", min_rating=2.5, max_price_per_night=Decimal("1500")
            ),
            violations=[override_v],
        )
        merged = engine.merge_constraints(base, override_cs)
        fields = [v.field for v in merged.violations]
        assert "a" in fields
        assert "b" in fields

    def test_duplicate_violations_not_repeated(self, engine):
        shared_v = ConstraintViolation(
            constraint_type="X", field="a", message="shared", severity=ConstraintSeverity.INFO
        )
        base = _make_minimal_cs(violations=[shared_v])
        override_cs = build_constraint_set(
            trip_id="ovr",
            origin_city="Kolkata",
            destination_city="Darjeeling",
            departure_date=FUTURE_DATE,
            num_days=4,
            num_travelers=2,
            time_constraint=TimeConstraint(),
            budget_constraint=base.budget_constraint,
            mobility_constraint=MobilityConstraint(),
            preference_constraint=PreferenceConstraint(
                dietary_restrictions=(), interests=(), pace="moderate"
            ),
            travel_constraint=TravelConstraint(
                allowed_modes=("train",), preferred_modes=("train",)
            ),
            accommodation_constraint=AccommodationConstraint(
                style="mid_range", min_rating=2.5, max_price_per_night=Decimal("1500")
            ),
            violations=[shared_v],
        )
        merged = engine.merge_constraints(base, override_cs)
        # shared_v should appear only once
        assert merged.violations.count(shared_v) == 1

    def test_merged_from_metadata_recorded(self, engine):
        base = _make_minimal_cs()
        override_cs = _make_minimal_cs()
        merged = engine.merge_constraints(base, override_cs)
        assert "merged_from" in merged.metadata

    def test_is_valid_recomputed(self, engine):
        error_v = ConstraintViolation(
            constraint_type="X", field="a", message="err", severity=ConstraintSeverity.ERROR
        )
        base = _make_minimal_cs()
        override_cs = _make_minimal_cs(violations=[error_v])
        merged = engine.merge_constraints(base, override_cs)
        assert merged.is_valid is False
