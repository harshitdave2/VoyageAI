"""
Unit tests for constraint domain models — Phase 5C.

Covers:
  - ConstraintSeverity enum values and string representations
  - ConstraintViolation is_blocking / is_warning_only properties
  - TimeConstraint has_departure_window / has_arrival_constraint
  - BudgetConstraint spendable_budget
  - MobilityConstraint has_mobility_restrictions
  - PreferenceConstraint properties (activities_per_day, dietary flags)
  - TravelConstraint allow_* properties and mode_count
  - AccommodationConstraint tier properties
  - ConstraintSet accessors (blockers, errors, warnings, infos, summary, counts)
  - build_constraint_set() factory correctness
"""

from __future__ import annotations

from datetime import date, time
from decimal import Decimal

import pytest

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
    _compute_has_warnings,
    _compute_is_valid,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_violation(
    severity: ConstraintSeverity = ConstraintSeverity.WARNING,
    constraint_type: str = "TestConstraint",
    field: str = "test_field",
    message: str = "Test violation message.",
) -> ConstraintViolation:
    return ConstraintViolation(
        constraint_type=constraint_type,
        field=field,
        message=message,
        severity=severity,
    )


def make_budget_constraint(
    total_budget: float = 50_000,
    transport_budget: float = 5_000,
    emergency_reserve: float = 2_000,
) -> BudgetConstraint:
    return BudgetConstraint(
        total_budget=Decimal(str(total_budget)),
        transport_budget=Decimal(str(transport_budget)),
        accommodation_daily=Decimal("3000"),
        food_daily=Decimal("1000"),
        activities_daily=Decimal("500"),
        local_travel_daily=Decimal("200"),
        shopping_budget=Decimal("2000"),
        emergency_reserve=Decimal(str(emergency_reserve)),
        misc_budget=Decimal("500"),
    )


def make_constraint_set(violations: list[ConstraintViolation] | None = None) -> ConstraintSet:
    """Build a minimal valid ConstraintSet for testing accessors."""
    violations = violations or []
    return build_constraint_set(
        trip_id="test-trip-id",
        origin_city="Mumbai",
        destination_city="Goa",
        departure_date=date(2027, 1, 15),
        num_days=5,
        num_travelers=2,
        time_constraint=TimeConstraint(),
        budget_constraint=make_budget_constraint(),
        mobility_constraint=MobilityConstraint(),
        preference_constraint=PreferenceConstraint(
            dietary_restrictions=(),
            interests=("heritage",),
            pace="moderate",
        ),
        travel_constraint=TravelConstraint(
            allowed_modes=("train", "bus"),
            preferred_modes=("train",),
        ),
        accommodation_constraint=AccommodationConstraint(
            style="mid_range",
            min_rating=2.5,
            max_price_per_night=Decimal("1500"),
        ),
        violations=violations,
    )


# ---------------------------------------------------------------------------
# ConstraintSeverity
# ---------------------------------------------------------------------------

class TestConstraintSeverity:
    def test_info_value(self):
        assert ConstraintSeverity.INFO.value == "info"

    def test_warning_value(self):
        assert ConstraintSeverity.WARNING.value == "warning"

    def test_error_value(self):
        assert ConstraintSeverity.ERROR.value == "error"

    def test_blocker_value(self):
        assert ConstraintSeverity.BLOCKER.value == "blocker"

    def test_str_enum_equality(self):
        assert ConstraintSeverity.INFO == "info"
        assert ConstraintSeverity.WARNING == "warning"
        assert ConstraintSeverity.ERROR == "error"
        assert ConstraintSeverity.BLOCKER == "blocker"

    def test_four_members(self):
        assert len(ConstraintSeverity) == 4


# ---------------------------------------------------------------------------
# ConstraintViolation
# ---------------------------------------------------------------------------

class TestConstraintViolation:
    def test_is_blocking_for_error(self):
        v = make_violation(severity=ConstraintSeverity.ERROR)
        assert v.is_blocking is True

    def test_is_blocking_for_blocker(self):
        v = make_violation(severity=ConstraintSeverity.BLOCKER)
        assert v.is_blocking is True

    def test_is_not_blocking_for_warning(self):
        v = make_violation(severity=ConstraintSeverity.WARNING)
        assert v.is_blocking is False

    def test_is_not_blocking_for_info(self):
        v = make_violation(severity=ConstraintSeverity.INFO)
        assert v.is_blocking is False

    def test_is_warning_only_for_warning(self):
        v = make_violation(severity=ConstraintSeverity.WARNING)
        assert v.is_warning_only is True

    def test_is_warning_only_for_info(self):
        v = make_violation(severity=ConstraintSeverity.INFO)
        assert v.is_warning_only is True

    def test_is_not_warning_only_for_error(self):
        v = make_violation(severity=ConstraintSeverity.ERROR)
        assert v.is_warning_only is False

    def test_is_not_warning_only_for_blocker(self):
        v = make_violation(severity=ConstraintSeverity.BLOCKER)
        assert v.is_warning_only is False

    def test_frozen_immutable(self):
        v = make_violation()
        with pytest.raises((AttributeError, TypeError)):
            v.message = "changed"  # type: ignore[misc]

    def test_value_and_expected_optional(self):
        v = ConstraintViolation(
            constraint_type="X",
            field="y",
            message="msg",
            severity=ConstraintSeverity.INFO,
        )
        assert v.value is None
        assert v.expected is None

    def test_value_and_expected_stored(self):
        v = ConstraintViolation(
            constraint_type="X",
            field="y",
            message="msg",
            severity=ConstraintSeverity.INFO,
            value=42,
            expected="<= 100",
        )
        assert v.value == 42
        assert v.expected == "<= 100"


# ---------------------------------------------------------------------------
# TimeConstraint
# ---------------------------------------------------------------------------

class TestTimeConstraint:
    def test_default_all_none(self):
        tc = TimeConstraint()
        assert tc.departure_earliest is None
        assert tc.departure_latest is None
        assert tc.arrival_latest is None
        assert tc.avoid_overnight is False
        assert tc.max_duration_minutes is None
        assert tc.preferred_departure is None

    def test_has_departure_window_true(self):
        tc = TimeConstraint(
            departure_earliest=time(6, 0),
            departure_latest=time(10, 0),
        )
        assert tc.has_departure_window() is True

    def test_has_departure_window_false_partial(self):
        tc = TimeConstraint(departure_earliest=time(6, 0))
        assert tc.has_departure_window() is False

    def test_has_departure_window_false_none(self):
        tc = TimeConstraint()
        assert tc.has_departure_window() is False

    def test_has_arrival_constraint_true(self):
        tc = TimeConstraint(arrival_latest=time(18, 0))
        assert tc.has_arrival_constraint() is True

    def test_has_arrival_constraint_false(self):
        tc = TimeConstraint()
        assert tc.has_arrival_constraint() is False

    def test_frozen(self):
        tc = TimeConstraint()
        with pytest.raises((AttributeError, TypeError)):
            tc.avoid_overnight = True  # type: ignore[misc]


# ---------------------------------------------------------------------------
# BudgetConstraint
# ---------------------------------------------------------------------------

class TestBudgetConstraint:
    def test_spendable_budget(self):
        bc = make_budget_constraint(total_budget=50_000, emergency_reserve=2_000)
        assert bc.spendable_budget == Decimal("48000")

    def test_spendable_budget_zero_reserve(self):
        bc = make_budget_constraint(total_budget=50_000, emergency_reserve=0)
        assert bc.spendable_budget == Decimal("50000")

    def test_accommodation_total_is_daily(self):
        bc = make_budget_constraint()
        assert bc.accommodation_total == bc.accommodation_daily

    def test_frozen(self):
        bc = make_budget_constraint()
        with pytest.raises((AttributeError, TypeError)):
            bc.currency = "USD"  # type: ignore[misc]

    def test_currency_default(self):
        bc = make_budget_constraint()
        assert bc.currency == "INR"

    def test_optional_fields_can_be_none(self):
        bc = BudgetConstraint(
            total_budget=Decimal("10000"),
            transport_budget=Decimal("2000"),
            accommodation_daily=None,
            food_daily=None,
            activities_daily=None,
            local_travel_daily=None,
            shopping_budget=None,
            emergency_reserve=Decimal("500"),
            misc_budget=None,
        )
        assert bc.accommodation_daily is None
        assert bc.food_daily is None


# ---------------------------------------------------------------------------
# MobilityConstraint
# ---------------------------------------------------------------------------

class TestMobilityConstraint:
    def test_default_no_restrictions(self):
        mc = MobilityConstraint()
        assert mc.has_mobility_restrictions is False

    def test_wheelchair_triggers_restriction(self):
        mc = MobilityConstraint(requires_wheelchair_access=True)
        assert mc.has_mobility_restrictions is True

    def test_elevator_triggers_restriction(self):
        mc = MobilityConstraint(requires_elevator=True)
        assert mc.has_mobility_restrictions is True

    def test_ground_floor_triggers_restriction(self):
        mc = MobilityConstraint(requires_ground_floor=True)
        assert mc.has_mobility_restrictions is True

    def test_max_walking_triggers_restriction(self):
        mc = MobilityConstraint(max_walking_minutes=15)
        assert mc.has_mobility_restrictions is True

    def test_avoids_stairs_triggers_restriction(self):
        mc = MobilityConstraint(avoids_stairs=True)
        assert mc.has_mobility_restrictions is True

    def test_notes_alone_no_restriction(self):
        mc = MobilityConstraint(notes="Some vague requirement")
        assert mc.has_mobility_restrictions is False

    def test_frozen(self):
        mc = MobilityConstraint()
        with pytest.raises((AttributeError, TypeError)):
            mc.avoids_stairs = True  # type: ignore[misc]


# ---------------------------------------------------------------------------
# PreferenceConstraint
# ---------------------------------------------------------------------------

class TestPreferenceConstraint:
    def test_no_dietary_restrictions_empty_tuple(self):
        pc = PreferenceConstraint(
            dietary_restrictions=(),
            interests=(),
            pace="moderate",
        )
        assert pc.has_no_dietary_restrictions is True

    def test_has_dietary_restrictions(self):
        pc = PreferenceConstraint(
            dietary_restrictions=("vegan",),
            interests=(),
            pace="moderate",
        )
        assert pc.has_no_dietary_restrictions is False

    def test_no_interests(self):
        pc = PreferenceConstraint(
            dietary_restrictions=(),
            interests=(),
            pace="relaxed",
        )
        assert pc.has_no_interests is True

    def test_has_interests(self):
        pc = PreferenceConstraint(
            dietary_restrictions=(),
            interests=("heritage", "food"),
            pace="moderate",
        )
        assert pc.has_no_interests is False

    def test_activities_per_day_relaxed(self):
        pc = PreferenceConstraint(
            dietary_restrictions=(), interests=(), pace="relaxed"
        )
        assert pc.activities_per_day == 2

    def test_activities_per_day_moderate(self):
        pc = PreferenceConstraint(
            dietary_restrictions=(), interests=(), pace="moderate"
        )
        assert pc.activities_per_day == 4

    def test_activities_per_day_packed(self):
        pc = PreferenceConstraint(
            dietary_restrictions=(), interests=(), pace="packed"
        )
        assert pc.activities_per_day == 6

    def test_activities_per_day_unknown_defaults_to_moderate(self):
        pc = PreferenceConstraint(
            dietary_restrictions=(), interests=(), pace="unknown"
        )
        assert pc.activities_per_day == 4

    def test_is_vegetarian_or_stricter_vegetarian(self):
        pc = PreferenceConstraint(
            dietary_restrictions=("vegetarian",), interests=(), pace="moderate"
        )
        assert pc.is_vegetarian_or_stricter is True

    def test_is_vegetarian_or_stricter_vegan(self):
        pc = PreferenceConstraint(
            dietary_restrictions=("vegan",), interests=(), pace="moderate"
        )
        assert pc.is_vegetarian_or_stricter is True

    def test_is_vegetarian_or_stricter_jain(self):
        pc = PreferenceConstraint(
            dietary_restrictions=("jain",), interests=(), pace="moderate"
        )
        assert pc.is_vegetarian_or_stricter is True

    def test_not_vegetarian_or_stricter(self):
        pc = PreferenceConstraint(
            dietary_restrictions=("halal",), interests=(), pace="moderate"
        )
        assert pc.is_vegetarian_or_stricter is False

    def test_requires_halal_true(self):
        pc = PreferenceConstraint(
            dietary_restrictions=("halal",), interests=(), pace="moderate"
        )
        assert pc.requires_halal is True

    def test_requires_halal_false(self):
        pc = PreferenceConstraint(
            dietary_restrictions=("vegan",), interests=(), pace="moderate"
        )
        assert pc.requires_halal is False

    def test_frozen(self):
        pc = PreferenceConstraint(
            dietary_restrictions=(), interests=(), pace="moderate"
        )
        with pytest.raises((AttributeError, TypeError)):
            pc.pace = "relaxed"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# TravelConstraint
# ---------------------------------------------------------------------------

class TestTravelConstraint:
    def test_allows_flight(self):
        tc = TravelConstraint(
            allowed_modes=("flight", "train"),
            preferred_modes=("flight",),
        )
        assert tc.allows_flight is True

    def test_not_allows_flight(self):
        tc = TravelConstraint(
            allowed_modes=("train", "bus"),
            preferred_modes=("train",),
        )
        assert tc.allows_flight is False

    def test_allows_train(self):
        tc = TravelConstraint(
            allowed_modes=("train",),
            preferred_modes=("train",),
        )
        assert tc.allows_train is True

    def test_allows_bus(self):
        tc = TravelConstraint(
            allowed_modes=("bus",),
            preferred_modes=("bus",),
        )
        assert tc.allows_bus is True

    def test_mode_count(self):
        tc = TravelConstraint(
            allowed_modes=("train", "bus", "flight"),
            preferred_modes=("train",),
        )
        assert tc.mode_count == 3

    def test_mode_count_empty(self):
        tc = TravelConstraint(
            allowed_modes=(),
            preferred_modes=(),
        )
        assert tc.mode_count == 0

    def test_direct_only_default_false(self):
        tc = TravelConstraint(
            allowed_modes=("train",),
            preferred_modes=("train",),
        )
        assert tc.direct_only is False

    def test_max_connections_none(self):
        tc = TravelConstraint(
            allowed_modes=("train",),
            preferred_modes=("train",),
        )
        assert tc.max_connections is None

    def test_frozen(self):
        tc = TravelConstraint(
            allowed_modes=("train",),
            preferred_modes=("train",),
        )
        with pytest.raises((AttributeError, TypeError)):
            tc.direct_only = True  # type: ignore[misc]


# ---------------------------------------------------------------------------
# AccommodationConstraint
# ---------------------------------------------------------------------------

class TestAccommodationConstraint:
    def test_is_budget_tier_backpacker(self):
        ac = AccommodationConstraint(
            style="backpacker", min_rating=0.0, max_price_per_night=Decimal("300")
        )
        assert ac.is_budget_tier is True

    def test_is_budget_tier_hostel(self):
        ac = AccommodationConstraint(
            style="hostel", min_rating=0.0, max_price_per_night=Decimal("300")
        )
        assert ac.is_budget_tier is True

    def test_is_budget_tier_budget(self):
        ac = AccommodationConstraint(
            style="budget", min_rating=0.0, max_price_per_night=Decimal("300")
        )
        assert ac.is_budget_tier is True

    def test_not_budget_tier_mid_range(self):
        ac = AccommodationConstraint(
            style="mid_range", min_rating=2.5, max_price_per_night=Decimal("1500")
        )
        assert ac.is_budget_tier is False

    def test_is_luxury_tier(self):
        ac = AccommodationConstraint(
            style="luxury", min_rating=4.0, max_price_per_night=Decimal("8000")
        )
        assert ac.is_luxury_tier is True

    def test_is_luxury_tier_premium(self):
        ac = AccommodationConstraint(
            style="premium", min_rating=4.0, max_price_per_night=Decimal("8000")
        )
        assert ac.is_luxury_tier is True

    def test_not_luxury_tier_mid_range(self):
        ac = AccommodationConstraint(
            style="mid_range", min_rating=2.5, max_price_per_night=Decimal("1500")
        )
        assert ac.is_luxury_tier is False

    def test_max_price_per_night_can_be_none(self):
        ac = AccommodationConstraint(
            style="mid_range", min_rating=2.5, max_price_per_night=None
        )
        assert ac.max_price_per_night is None

    def test_frozen(self):
        ac = AccommodationConstraint(
            style="mid_range", min_rating=2.5, max_price_per_night=Decimal("1500")
        )
        with pytest.raises((AttributeError, TypeError)):
            ac.style = "luxury"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# ConstraintSet accessors
# ---------------------------------------------------------------------------

class TestConstraintSetAccessors:
    def test_no_violations_is_valid(self):
        cs = make_constraint_set([])
        assert cs.is_valid is True

    def test_no_violations_no_warnings(self):
        cs = make_constraint_set([])
        assert cs.has_warnings is False

    def test_warning_does_not_invalidate(self):
        cs = make_constraint_set([make_violation(ConstraintSeverity.WARNING)])
        assert cs.is_valid is True

    def test_info_does_not_invalidate(self):
        cs = make_constraint_set([make_violation(ConstraintSeverity.INFO)])
        assert cs.is_valid is True

    def test_error_invalidates(self):
        cs = make_constraint_set([make_violation(ConstraintSeverity.ERROR)])
        assert cs.is_valid is False

    def test_blocker_invalidates(self):
        cs = make_constraint_set([make_violation(ConstraintSeverity.BLOCKER)])
        assert cs.is_valid is False

    def test_blockers_property(self):
        v = make_violation(ConstraintSeverity.BLOCKER)
        cs = make_constraint_set([v])
        assert cs.blockers == [v]

    def test_errors_property(self):
        v = make_violation(ConstraintSeverity.ERROR)
        cs = make_constraint_set([v])
        assert cs.errors == [v]

    def test_warnings_property(self):
        v = make_violation(ConstraintSeverity.WARNING)
        cs = make_constraint_set([v])
        assert cs.warnings == [v]

    def test_infos_property(self):
        v = make_violation(ConstraintSeverity.INFO)
        cs = make_constraint_set([v])
        assert cs.infos == [v]

    def test_violation_count(self):
        cs = make_constraint_set([
            make_violation(ConstraintSeverity.ERROR),
            make_violation(ConstraintSeverity.WARNING),
            make_violation(ConstraintSeverity.INFO),
        ])
        assert cs.violation_count == 3

    def test_blocker_count(self):
        cs = make_constraint_set([
            make_violation(ConstraintSeverity.BLOCKER),
            make_violation(ConstraintSeverity.BLOCKER),
            make_violation(ConstraintSeverity.WARNING),
        ])
        assert cs.blocker_count == 2

    def test_summary_valid_no_warnings(self):
        cs = make_constraint_set([])
        assert cs.summary == "Valid — no violations."

    def test_summary_valid_with_warnings(self):
        cs = make_constraint_set([make_violation(ConstraintSeverity.WARNING)])
        assert "Valid with" in cs.summary
        assert "warning" in cs.summary

    def test_summary_invalid_blocker(self):
        cs = make_constraint_set([make_violation(ConstraintSeverity.BLOCKER)])
        assert "INVALID" in cs.summary
        assert "blocker" in cs.summary

    def test_summary_invalid_error(self):
        cs = make_constraint_set([make_violation(ConstraintSeverity.ERROR)])
        assert "INVALID" in cs.summary
        assert "error" in cs.summary

    def test_violations_tuple_immutable(self):
        cs = make_constraint_set([make_violation()])
        assert isinstance(cs.violations, tuple)


# ---------------------------------------------------------------------------
# build_constraint_set factory
# ---------------------------------------------------------------------------

class TestBuildConstraintSet:
    def test_factory_computes_is_valid_true(self):
        cs = make_constraint_set([make_violation(ConstraintSeverity.WARNING)])
        assert cs.is_valid is True

    def test_factory_computes_is_valid_false(self):
        cs = make_constraint_set([make_violation(ConstraintSeverity.ERROR)])
        assert cs.is_valid is False

    def test_factory_computes_has_warnings_true(self):
        cs = make_constraint_set([make_violation(ConstraintSeverity.WARNING)])
        assert cs.has_warnings is True

    def test_factory_computes_has_warnings_false(self):
        cs = make_constraint_set([])
        assert cs.has_warnings is False

    def test_factory_preserves_trip_fields(self):
        cs = make_constraint_set()
        assert cs.origin_city == "Mumbai"
        assert cs.destination_city == "Goa"
        assert cs.num_days == 5
        assert cs.num_travelers == 2

    def test_factory_violations_stored_as_tuple(self):
        violations = [make_violation(ConstraintSeverity.INFO)]
        cs = build_constraint_set(
            trip_id=None,
            origin_city="Delhi",
            destination_city="Agra",
            departure_date=date(2027, 3, 1),
            num_days=2,
            num_travelers=1,
            time_constraint=TimeConstraint(),
            budget_constraint=make_budget_constraint(),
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
            violations=violations,
        )
        assert isinstance(cs.violations, tuple)
        assert len(cs.violations) == 1

    def test_factory_metadata_defaults_empty(self):
        cs = make_constraint_set()
        assert isinstance(cs.metadata, dict)

    def test_factory_metadata_preserved(self):
        bc = make_budget_constraint()
        cs = build_constraint_set(
            trip_id=None,
            origin_city="Delhi",
            destination_city="Agra",
            departure_date=date(2027, 3, 1),
            num_days=2,
            num_travelers=1,
            time_constraint=TimeConstraint(),
            budget_constraint=bc,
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
            violations=[],
            metadata={"source": "test", "version": "5C"},
        )
        assert cs.metadata["source"] == "test"
        assert cs.metadata["version"] == "5C"


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

class TestPrivateHelpers:
    def test_compute_is_valid_empty(self):
        assert _compute_is_valid([]) is True

    def test_compute_is_valid_warning_only(self):
        assert _compute_is_valid([make_violation(ConstraintSeverity.WARNING)]) is True

    def test_compute_is_valid_error(self):
        assert _compute_is_valid([make_violation(ConstraintSeverity.ERROR)]) is False

    def test_compute_is_valid_blocker(self):
        assert _compute_is_valid([make_violation(ConstraintSeverity.BLOCKER)]) is False

    def test_compute_has_warnings_empty(self):
        assert _compute_has_warnings([]) is False

    def test_compute_has_warnings_info(self):
        assert _compute_has_warnings([make_violation(ConstraintSeverity.INFO)]) is True

    def test_compute_has_warnings_warning(self):
        assert _compute_has_warnings([make_violation(ConstraintSeverity.WARNING)]) is True

    def test_compute_has_warnings_error_only(self):
        # ERROR is not in _WARNING_SEVERITIES, but there IS a warning somewhere
        assert _compute_has_warnings([make_violation(ConstraintSeverity.ERROR)]) is False
