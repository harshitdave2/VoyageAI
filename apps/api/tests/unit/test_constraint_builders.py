"""
Unit tests for all four constraint builders — Phase 5C.

Covers:
  TransportConstraintBuilder:
    - happy path (valid modes, feasible, no violations)
    - BLOCKER: no modes configured
    - ERROR: transport infeasible
    - WARNING: fallback used
    - WARNING: selected_route_cost > transport_budget
    - INFO: only one mode
    - preferred_modes ordering (selected first)

  BudgetConstraintBuilder:
    - happy path maps allocation fields correctly
    - BLOCKER: infeasible allocation
    - ERROR: emergency reserve < ₹500
    - ERROR: negative transport budget
    - WARNING: fit_score below 0.35
    - INFO: zero food daily
    - INFO: zero activities daily

  PreferenceConstraintBuilder:
    - happy path maps dietary/interests/pace/seat_class correctly
    - WARNING: contradictory dietary (vegan + non_vegetarian)
    - WARNING: unknown pace (normalised to moderate)
    - INFO: empty interests
    - Mobility: wheelchair extracted from notes
    - Mobility: elevator extracted from notes
    - Mobility: avoids stairs extracted
    - Mobility: ground floor extracted
    - Mobility: max_walking_minutes extracted
    - WARNING: mobility notes present but unrecognised

  AccommodationConstraintBuilder:
    - happy path mid_range
    - happy path backpacker
    - happy path luxury
    - ERROR: accommodation_daily is None
    - ERROR: accommodation_daily is zero
    - WARNING: max_price_per_night below tier minimum
    - INFO: unknown style falls back to mid_range
    - Accessibility propagated from MobilityConstraint
"""

from __future__ import annotations

from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from services.constraints.builders.accommodation import AccommodationConstraintBuilder
from services.constraints.builders.budget import BudgetConstraintBuilder
from services.constraints.builders.preference import PreferenceConstraintBuilder
from services.constraints.builders.transport import TransportConstraintBuilder
from services.constraints.domain import (
    ConstraintSeverity,
    MobilityConstraint,
)
from services.budget.domain import (
    AllocationDetail,
    BudgetAllocation,
    BudgetCategory,
    BudgetProfile,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_allocation(
    total_budget: float = 50_000,
    transport: float = 5_000,
    accommodation: float = 15_000,
    food: float = 10_000,
    activities: float = 5_000,
    local_travel: float = 3_000,
    shopping: float = 4_000,
    emergency: float = 2_500,
    misc: float = 5_500,
    is_feasible: bool = True,
    feasibility_message: str | None = None,
    num_days: int = 5,
) -> BudgetAllocation:
    total = Decimal(str(total_budget))
    profile = BudgetProfile(
        total_budget=total,
        num_days=num_days,
        num_travelers=2,
        accommodation_style="mid_range",
        city="Goa",
    )

    def _detail(cat, amount, has_daily=True):
        amt = Decimal(str(amount))
        daily = (amt / Decimal(num_days)).quantize(Decimal("0.01")) if has_daily else None
        return AllocationDetail(
            category=cat,
            amount=amt,
            fraction=(amt / total).quantize(Decimal("0.0001")),
            daily_amount=daily,
            reason="test",
        )

    details = {
        BudgetCategory.TRANSPORT:      _detail(BudgetCategory.TRANSPORT,      transport,      has_daily=False),
        BudgetCategory.ACCOMMODATION:  _detail(BudgetCategory.ACCOMMODATION,  accommodation),
        BudgetCategory.FOOD:           _detail(BudgetCategory.FOOD,           food),
        BudgetCategory.ACTIVITIES:     _detail(BudgetCategory.ACTIVITIES,     activities),
        BudgetCategory.LOCAL_TRAVEL:   _detail(BudgetCategory.LOCAL_TRAVEL,   local_travel),
        BudgetCategory.SHOPPING:       _detail(BudgetCategory.SHOPPING,       shopping),
        BudgetCategory.EMERGENCY:      _detail(BudgetCategory.EMERGENCY,      emergency),
        BudgetCategory.MISC:           _detail(BudgetCategory.MISC,           misc),
    }

    return BudgetAllocation(
        profile=profile,
        strategy_name="mid_range",
        details=details,
        is_feasible=is_feasible,
        feasibility_message=feasibility_message,
        allocation_notes=[],
        total_allocated=total,
    )


# ---------------------------------------------------------------------------
# TransportConstraintBuilder
# ---------------------------------------------------------------------------

class TestTransportConstraintBuilder:
    @pytest.fixture
    def builder(self) -> TransportConstraintBuilder:
        return TransportConstraintBuilder()

    def test_happy_path_no_violations(self, builder):
        constraint, violations = builder.build(
            transport_modes=["train", "bus"],
            transport_feasible=True,
        )
        # Only the INFO single-mode violation should be absent (two modes)
        non_info = [v for v in violations if v.severity != ConstraintSeverity.INFO]
        assert non_info == []

    def test_allowed_modes_normalised(self, builder):
        constraint, _ = builder.build(
            transport_modes=["TRAIN", "  Bus  "],
            transport_feasible=True,
        )
        assert "train" in constraint.allowed_modes
        assert "bus" in constraint.allowed_modes

    def test_allowed_modes_deduplicated(self, builder):
        constraint, _ = builder.build(
            transport_modes=["train", "train", "bus"],
            transport_feasible=True,
        )
        assert constraint.allowed_modes.count("train") == 1

    def test_blocker_no_modes(self, builder):
        _, violations = builder.build(
            transport_modes=[],
            transport_feasible=True,
        )
        blockers = [v for v in violations if v.severity == ConstraintSeverity.BLOCKER]
        assert len(blockers) == 1
        assert "allowed_modes" in blockers[0].field

    def test_error_infeasible(self, builder):
        _, violations = builder.build(
            transport_modes=["train"],
            transport_feasible=False,
        )
        errors = [v for v in violations if v.severity == ConstraintSeverity.ERROR]
        assert len(errors) == 1
        assert "transport_feasible" in errors[0].field

    def test_warning_fallback_used(self, builder):
        _, violations = builder.build(
            transport_modes=["train"],
            transport_feasible=True,
            has_fallback=True,
            selected_mode="bus",
        )
        warnings = [v for v in violations if v.severity == ConstraintSeverity.WARNING]
        assert any("fallback" in v.field or "has_fallback" in v.field for v in warnings)

    def test_no_fallback_warning_when_infeasible(self, builder):
        """has_fallback + infeasible should not emit the fallback WARNING (infeasible already covers it)."""
        _, violations = builder.build(
            transport_modes=["train"],
            transport_feasible=False,
            has_fallback=True,
        )
        warnings = [v for v in violations if v.severity == ConstraintSeverity.WARNING]
        assert not any("has_fallback" in v.field for v in warnings)

    def test_warning_route_cost_exceeds_budget(self, builder):
        _, violations = builder.build(
            transport_modes=["flight"],
            transport_feasible=True,
            selected_route_cost=Decimal("15000"),
            transport_budget=Decimal("8000"),
        )
        warnings = [v for v in violations if v.severity == ConstraintSeverity.WARNING]
        assert any("selected_route_cost" in v.field for v in warnings)

    def test_no_cost_warning_within_budget(self, builder):
        _, violations = builder.build(
            transport_modes=["train"],
            transport_feasible=True,
            selected_route_cost=Decimal("3000"),
            transport_budget=Decimal("8000"),
        )
        cost_warnings = [
            v for v in violations
            if v.severity == ConstraintSeverity.WARNING and "cost" in v.field
        ]
        assert cost_warnings == []

    def test_info_single_mode(self, builder):
        _, violations = builder.build(
            transport_modes=["train"],
            transport_feasible=True,
        )
        infos = [v for v in violations if v.severity == ConstraintSeverity.INFO]
        assert len(infos) == 1

    def test_no_info_multiple_modes(self, builder):
        _, violations = builder.build(
            transport_modes=["train", "bus"],
            transport_feasible=True,
        )
        infos = [v for v in violations if v.severity == ConstraintSeverity.INFO]
        assert infos == []

    def test_preferred_modes_selected_first(self, builder):
        constraint, _ = builder.build(
            transport_modes=["train", "bus"],
            transport_feasible=True,
            selected_mode="bus",
        )
        assert constraint.preferred_modes[0] == "bus"

    def test_direct_only_set(self, builder):
        constraint, _ = builder.build(
            transport_modes=["train"],
            transport_feasible=True,
            direct_only=True,
        )
        assert constraint.direct_only is True

    def test_max_connections_set(self, builder):
        constraint, _ = builder.build(
            transport_modes=["train"],
            transport_feasible=True,
            max_connections=2,
        )
        assert constraint.max_connections == 2

    def test_constraint_shape(self, builder):
        from services.constraints.domain import TravelConstraint
        constraint, _ = builder.build(
            transport_modes=["train"],
            transport_feasible=True,
        )
        assert isinstance(constraint, TravelConstraint)


# ---------------------------------------------------------------------------
# BudgetConstraintBuilder
# ---------------------------------------------------------------------------

class TestBudgetConstraintBuilder:
    @pytest.fixture
    def builder(self) -> BudgetConstraintBuilder:
        return BudgetConstraintBuilder()

    def test_happy_path_no_violations(self, builder):
        allocation = make_allocation()
        constraint, violations = builder.build(allocation)
        # INFO violations are acceptable (zero budget categories)
        blocking = [v for v in violations if v.is_blocking]
        assert blocking == []

    def test_maps_total_budget(self, builder):
        allocation = make_allocation(total_budget=50_000)
        constraint, _ = builder.build(allocation)
        assert constraint.total_budget == Decimal("50000")

    def test_maps_transport_budget(self, builder):
        allocation = make_allocation(transport=7_500)
        constraint, _ = builder.build(allocation)
        assert constraint.transport_budget == Decimal("7500")

    def test_maps_accommodation_daily(self, builder):
        allocation = make_allocation(accommodation=15_000, num_days=5)
        constraint, _ = builder.build(allocation)
        assert constraint.accommodation_daily == Decimal("3000")

    def test_maps_emergency_reserve(self, builder):
        allocation = make_allocation(emergency=2_500)
        constraint, _ = builder.build(allocation)
        assert constraint.emergency_reserve == Decimal("2500")

    def test_maps_currency(self, builder):
        allocation = make_allocation()
        constraint, _ = builder.build(allocation)
        assert constraint.currency == "INR"

    def test_blocker_infeasible_allocation(self, builder):
        allocation = make_allocation(is_feasible=False, feasibility_message="Too much transport")
        _, violations = builder.build(allocation)
        blockers = [v for v in violations if v.severity == ConstraintSeverity.BLOCKER]
        assert len(blockers) == 1
        assert "total_budget" in blockers[0].field

    def test_blocker_uses_feasibility_message(self, builder):
        allocation = make_allocation(is_feasible=False, feasibility_message="Custom reason")
        _, violations = builder.build(allocation)
        blocker = next(v for v in violations if v.severity == ConstraintSeverity.BLOCKER)
        assert "Custom reason" in blocker.message

    def test_error_emergency_below_minimum(self, builder):
        allocation = make_allocation(emergency=100)
        _, violations = builder.build(allocation)
        errors = [v for v in violations if v.severity == ConstraintSeverity.ERROR]
        assert any("emergency_reserve" in e.field for e in errors)

    def test_warning_tight_fit_score(self, builder):
        allocation = make_allocation()
        _, violations = builder.build(allocation, fit_score=0.20)
        warnings = [v for v in violations if v.severity == ConstraintSeverity.WARNING]
        assert any("fit_score" in w.field for w in warnings)

    def test_no_warning_comfortable_fit_score(self, builder):
        allocation = make_allocation()
        _, violations = builder.build(allocation, fit_score=0.75)
        fit_warnings = [
            v for v in violations
            if v.severity == ConstraintSeverity.WARNING and "fit_score" in v.field
        ]
        assert fit_warnings == []

    def test_info_zero_food_daily(self, builder):
        allocation = make_allocation(food=0)
        _, violations = builder.build(allocation)
        infos = [v for v in violations if v.severity == ConstraintSeverity.INFO]
        assert any("food_daily" in i.field for i in infos)

    def test_info_zero_activities_daily(self, builder):
        allocation = make_allocation(activities=0)
        _, violations = builder.build(allocation)
        infos = [v for v in violations if v.severity == ConstraintSeverity.INFO]
        assert any("activities_daily" in i.field for i in infos)

    def test_no_fit_score_violations_when_none(self, builder):
        allocation = make_allocation()
        _, violations = builder.build(allocation, fit_score=None)
        fit_violations = [
            v for v in violations if "fit_score" in v.field
        ]
        assert fit_violations == []

    def test_constraint_type_is_budget_constraint(self, builder):
        from services.constraints.domain import BudgetConstraint
        allocation = make_allocation()
        constraint, _ = builder.build(allocation)
        assert isinstance(constraint, BudgetConstraint)


# ---------------------------------------------------------------------------
# PreferenceConstraintBuilder
# ---------------------------------------------------------------------------

class TestPreferenceConstraintBuilder:
    @pytest.fixture
    def builder(self) -> PreferenceConstraintBuilder:
        return PreferenceConstraintBuilder()

    def test_happy_path_no_violations(self, builder):
        pref, mob, violations = builder.build(
            dietary=["vegetarian"],
            interests=["heritage", "food"],
            pace="moderate",
        )
        # Only INFO (interests present) would fire; no interests = INFO, but we have interests
        blocking = [v for v in violations if v.is_blocking]
        assert blocking == []

    def test_maps_dietary_normalised(self, builder):
        pref, _, _ = builder.build(
            dietary=["Vegan", "GLUTEN_FREE"],
            interests=[],
            pace="moderate",
        )
        assert "vegan" in pref.dietary_restrictions
        assert "gluten_free" in pref.dietary_restrictions

    def test_maps_interests(self, builder):
        pref, _, _ = builder.build(
            dietary=[],
            interests=["heritage", "food"],
            pace="relaxed",
        )
        assert "heritage" in pref.interests
        assert "food" in pref.interests

    def test_maps_pace(self, builder):
        pref, _, _ = builder.build(dietary=[], interests=[], pace="packed")
        assert pref.pace == "packed"

    def test_maps_seat_class(self, builder):
        pref, _, _ = builder.build(
            dietary=[], interests=[], pace="moderate", seat_class="business"
        )
        assert pref.seat_class_preference == "business"

    def test_warning_contradictory_dietary_vegan_nonveg(self, builder):
        _, _, violations = builder.build(
            dietary=["vegan", "non_vegetarian"],
            interests=[],
            pace="moderate",
        )
        warnings = [v for v in violations if v.severity == ConstraintSeverity.WARNING]
        assert any("dietary" in w.field for w in warnings)

    def test_warning_contradictory_dietary_jain_nonveg(self, builder):
        _, _, violations = builder.build(
            dietary=["jain", "non_vegetarian"],
            interests=[],
            pace="moderate",
        )
        warnings = [v for v in violations if v.severity == ConstraintSeverity.WARNING]
        assert any("dietary" in w.field for w in warnings)

    def test_no_dietary_warning_compatible_choices(self, builder):
        _, _, violations = builder.build(
            dietary=["vegetarian", "gluten_free"],
            interests=[],
            pace="moderate",
        )
        dietary_warnings = [
            v for v in violations
            if v.severity == ConstraintSeverity.WARNING and "dietary" in v.field
        ]
        assert dietary_warnings == []

    def test_info_empty_interests(self, builder):
        _, _, violations = builder.build(dietary=[], interests=[], pace="moderate")
        infos = [v for v in violations if v.severity == ConstraintSeverity.INFO]
        assert any("interests" in i.field for i in infos)

    def test_no_info_when_interests_present(self, builder):
        _, _, violations = builder.build(
            dietary=[], interests=["heritage"], pace="moderate"
        )
        interest_infos = [
            v for v in violations
            if v.severity == ConstraintSeverity.INFO and "interests" in v.field
        ]
        assert interest_infos == []

    def test_unknown_pace_normalised_to_moderate(self, builder):
        pref, _, violations = builder.build(
            dietary=[], interests=[], pace="turbo_speed"
        )
        assert pref.pace == "moderate"
        pace_warnings = [
            v for v in violations
            if v.severity == ConstraintSeverity.WARNING and "pace" in v.field
        ]
        assert len(pace_warnings) == 1

    def test_mobility_wheelchair_extracted(self, builder):
        _, mob, _ = builder.build(
            dietary=[], interests=[], pace="moderate",
            mobility_notes="Wheelchair accessible hotels only",
        )
        assert mob.requires_wheelchair_access is True

    def test_mobility_elevator_extracted(self, builder):
        _, mob, _ = builder.build(
            dietary=[], interests=[], pace="moderate",
            mobility_notes="Need elevator access",
        )
        assert mob.requires_elevator is True

    def test_mobility_avoids_stairs_extracted(self, builder):
        _, mob, _ = builder.build(
            dietary=[], interests=[], pace="moderate",
            mobility_notes="Avoid stairs at all places",
        )
        assert mob.avoids_stairs is True

    def test_mobility_ground_floor_extracted(self, builder):
        _, mob, _ = builder.build(
            dietary=[], interests=[], pace="moderate",
            mobility_notes="Ground floor room only",
        )
        assert mob.requires_ground_floor is True

    def test_mobility_max_walking_minutes_extracted(self, builder):
        _, mob, _ = builder.build(
            dietary=[], interests=[], pace="moderate",
            mobility_notes="Please ensure I don't need to walk 10 minutes between spots",
        )
        assert mob.max_walking_minutes == 10

    def test_mobility_notes_preserved(self, builder):
        notes = "Some mobility notes"
        _, mob, _ = builder.build(
            dietary=[], interests=[], pace="moderate",
            mobility_notes=notes,
        )
        assert mob.notes == notes

    def test_mobility_none_notes_no_restrictions(self, builder):
        _, mob, _ = builder.build(dietary=[], interests=[], pace="moderate")
        assert mob.has_mobility_restrictions is False
        assert mob.notes is None

    def test_warning_mobility_notes_unrecognised(self, builder):
        _, _, violations = builder.build(
            dietary=[], interests=[], pace="moderate",
            mobility_notes="I prefer low floors and easy access",
        )
        warnings = [v for v in violations if v.severity == ConstraintSeverity.WARNING]
        assert any("notes" in w.field for w in warnings)


# ---------------------------------------------------------------------------
# AccommodationConstraintBuilder
# ---------------------------------------------------------------------------

class TestAccommodationConstraintBuilder:
    @pytest.fixture
    def builder(self) -> AccommodationConstraintBuilder:
        return AccommodationConstraintBuilder()

    def test_happy_path_mid_range(self, builder):
        constraint, violations = builder.build(
            accommodation_style="mid_range",
            accommodation_daily=Decimal("3500"),
            num_travelers=2,
        )
        blocking = [v for v in violations if v.is_blocking]
        assert blocking == []
        assert constraint.style == "mid_range"

    def test_mid_range_min_rating(self, builder):
        constraint, _ = builder.build(
            accommodation_style="mid_range",
            accommodation_daily=Decimal("3500"),
            num_travelers=2,
        )
        assert constraint.min_rating == 2.5

    def test_backpacker_style(self, builder):
        constraint, violations = builder.build(
            accommodation_style="backpacker",
            accommodation_daily=Decimal("600"),
            num_travelers=2,
        )
        assert constraint.style == "backpacker"
        assert constraint.min_rating == 0.0

    def test_luxury_style(self, builder):
        constraint, violations = builder.build(
            accommodation_style="luxury",
            accommodation_daily=Decimal("20000"),
            num_travelers=2,
        )
        assert constraint.style == "luxury"
        assert constraint.min_rating == 4.0

    def test_max_price_per_night_computed(self, builder):
        """₹3500 per day / 2 travelers = ₹1750 per person per night."""
        constraint, _ = builder.build(
            accommodation_style="mid_range",
            accommodation_daily=Decimal("3500"),
            num_travelers=2,
        )
        assert constraint.max_price_per_night == Decimal("1750.00")

    def test_error_accommodation_daily_none(self, builder):
        _, violations = builder.build(
            accommodation_style="mid_range",
            accommodation_daily=None,
            num_travelers=2,
        )
        errors = [v for v in violations if v.severity == ConstraintSeverity.ERROR]
        assert any("accommodation_daily" in e.field for e in errors)

    def test_error_accommodation_daily_zero(self, builder):
        _, violations = builder.build(
            accommodation_style="mid_range",
            accommodation_daily=Decimal("0"),
            num_travelers=2,
        )
        errors = [v for v in violations if v.severity == ConstraintSeverity.ERROR]
        assert any("accommodation_daily" in e.field for e in errors)

    def test_max_price_per_night_none_when_error(self, builder):
        constraint, _ = builder.build(
            accommodation_style="mid_range",
            accommodation_daily=None,
            num_travelers=2,
        )
        assert constraint.max_price_per_night is None

    def test_warning_price_below_tier_minimum(self, builder):
        """₹200 daily / 2 travelers = ₹100/night < mid_range min of ₹1500."""
        _, violations = builder.build(
            accommodation_style="mid_range",
            accommodation_daily=Decimal("200"),
            num_travelers=2,
        )
        warnings = [v for v in violations if v.severity == ConstraintSeverity.WARNING]
        assert any("max_price_per_night" in w.field for w in warnings)

    def test_info_unknown_style(self, builder):
        _, violations = builder.build(
            accommodation_style="cabin_in_forest",
            accommodation_daily=Decimal("3500"),
            num_travelers=2,
        )
        infos = [v for v in violations if v.severity == ConstraintSeverity.INFO]
        assert any("style" in i.field for i in infos)

    def test_unknown_style_defaults_to_mid_range(self, builder):
        constraint, _ = builder.build(
            accommodation_style="treehouse",
            accommodation_daily=Decimal("3500"),
            num_travelers=2,
        )
        assert constraint.style == "mid_range"

    def test_accessibility_propagated_from_mobility(self, builder):
        mob = MobilityConstraint(requires_wheelchair_access=True)
        constraint, _ = builder.build(
            accommodation_style="mid_range",
            accommodation_daily=Decimal("3500"),
            num_travelers=2,
            mobility=mob,
        )
        assert constraint.requires_accessibility is True

    def test_no_accessibility_without_mobility(self, builder):
        constraint, _ = builder.build(
            accommodation_style="mid_range",
            accommodation_daily=Decimal("3500"),
            num_travelers=2,
        )
        assert constraint.requires_accessibility is False

    def test_no_accessibility_with_none_mobility(self, builder):
        constraint, _ = builder.build(
            accommodation_style="mid_range",
            accommodation_daily=Decimal("3500"),
            num_travelers=2,
            mobility=None,
        )
        assert constraint.requires_accessibility is False

    def test_single_traveler_price_calculation(self, builder):
        """₹2000 / 1 traveler = ₹2000/night."""
        constraint, _ = builder.build(
            accommodation_style="mid_range",
            accommodation_daily=Decimal("2000"),
            num_travelers=1,
        )
        assert constraint.max_price_per_night == Decimal("2000.00")

    def test_style_aliases_hostel_to_backpacker(self, builder):
        constraint, _ = builder.build(
            accommodation_style="hostel",
            accommodation_daily=Decimal("600"),
            num_travelers=1,
        )
        assert constraint.style == "backpacker"

    def test_style_aliases_boutique_to_mid_range(self, builder):
        constraint, _ = builder.build(
            accommodation_style="boutique",
            accommodation_daily=Decimal("5000"),
            num_travelers=2,
        )
        assert constraint.style == "mid_range"
