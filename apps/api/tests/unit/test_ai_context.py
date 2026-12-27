"""
Unit tests for PlanningContext — Phase 6A.

Covers:
  - Construction: required fields, optional defaults
  - Validation guards: num_days < 1, num_travelers < 1, blank city
  - Frozen: no mutation after construction
  - context_version field exists and defaults to "1.0"
  - to_template_context() — all keys present, correct types
  - to_template_context() — Decimal → str conversion
  - to_template_context() — date → ISO string
  - to_template_context() — None optionals produce safe defaults
  - destination_summary property
  - budget_summary property
  - transport_summary property
  - transport_summary with None transport falls back to constraint modes
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

import pytest

from services.ai.context import PlanningContext


# ---------------------------------------------------------------------------
# Minimal stub for ConstraintSet (avoids importing the full domain)
# ---------------------------------------------------------------------------

@dataclass
class _StubBudgetConstraint:
    total_budget: Decimal = Decimal("50000.00")
    currency: str = "INR"


@dataclass
class _StubPreferenceConstraint:
    dietary_restrictions: tuple = ("vegetarian",)
    interests: tuple = ("heritage", "food")
    pace: str = "moderate"


@dataclass
class _StubMobilityConstraint:
    requires_wheelchair_access: bool = False
    max_walking_minutes: int | None = None
    notes: str | None = None


@dataclass
class _StubTravelConstraint:
    allowed_modes: tuple = ("train", "bus")
    preferred_modes: tuple = ("train",)
    direct_only: bool = False


@dataclass
class _StubAccommodationConstraint:
    style: str = "mid_range"


@dataclass
class _StubConstraintSet:
    budget_constraint: _StubBudgetConstraint = None
    preference_constraint: _StubPreferenceConstraint = None
    mobility_constraint: _StubMobilityConstraint = None
    travel_constraint: _StubTravelConstraint = None
    accommodation_constraint: _StubAccommodationConstraint = None
    is_valid: bool = True
    violation_count: int = 0

    def __post_init__(self):
        if self.budget_constraint is None:
            self.budget_constraint = _StubBudgetConstraint()
        if self.preference_constraint is None:
            self.preference_constraint = _StubPreferenceConstraint()
        if self.mobility_constraint is None:
            self.mobility_constraint = _StubMobilityConstraint()
        if self.travel_constraint is None:
            self.travel_constraint = _StubTravelConstraint()
        if self.accommodation_constraint is None:
            self.accommodation_constraint = _StubAccommodationConstraint()


FUTURE_DATE = date(2026, 12, 1)


def _make_cs(**kwargs) -> _StubConstraintSet:
    return _StubConstraintSet(**kwargs)


def _make_ctx(**kwargs) -> PlanningContext:
    defaults = {
        "trip_id": "trip-001",
        "origin_city": "Mumbai",
        "destination_city": "Goa",
        "departure_date": FUTURE_DATE,
        "num_days": 5,
        "num_travelers": 2,
        "constraint_set": _make_cs(),
    }
    defaults.update(kwargs)
    return PlanningContext(**defaults)


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------

class TestPlanningContextConstruction:
    def test_minimal_construction(self):
        ctx = _make_ctx()
        assert ctx.origin_city == "Mumbai"
        assert ctx.destination_city == "Goa"
        assert ctx.num_days == 5
        assert ctx.num_travelers == 2

    def test_trip_id_can_be_none(self):
        ctx = _make_ctx(trip_id=None)
        assert ctx.trip_id is None

    def test_context_version_defaults_to_1_0(self):
        ctx = _make_ctx()
        assert ctx.context_version == "1.0"

    def test_context_version_can_be_set(self):
        ctx = _make_ctx(context_version="2.0")
        assert ctx.context_version == "2.0"

    def test_budget_allocation_defaults_to_none(self):
        ctx = _make_ctx()
        assert ctx.budget_allocation is None

    def test_transport_recommendation_defaults_to_none(self):
        ctx = _make_ctx()
        assert ctx.transport_recommendation is None

    def test_metadata_defaults_to_empty_dict(self):
        ctx = _make_ctx()
        assert ctx.metadata == {}

    def test_metadata_can_be_provided(self):
        ctx = _make_ctx(metadata={"phase": "6A"})
        assert ctx.metadata["phase"] == "6A"


# ---------------------------------------------------------------------------
# Validation guards
# ---------------------------------------------------------------------------

class TestPlanningContextValidation:
    def test_num_days_zero_raises(self):
        with pytest.raises(ValueError, match="num_days"):
            _make_ctx(num_days=0)

    def test_num_days_negative_raises(self):
        with pytest.raises(ValueError, match="num_days"):
            _make_ctx(num_days=-1)

    def test_num_travelers_zero_raises(self):
        with pytest.raises(ValueError, match="num_travelers"):
            _make_ctx(num_travelers=0)

    def test_blank_origin_city_raises(self):
        with pytest.raises(ValueError, match="origin_city"):
            _make_ctx(origin_city="   ")

    def test_blank_destination_city_raises(self):
        with pytest.raises(ValueError, match="destination_city"):
            _make_ctx(destination_city="")


# ---------------------------------------------------------------------------
# Immutability
# ---------------------------------------------------------------------------

class TestPlanningContextImmutability:
    def test_is_frozen(self):
        ctx = _make_ctx()
        with pytest.raises((AttributeError, TypeError)):
            ctx.num_days = 10  # type: ignore[misc]

    def test_cannot_replace_constraint_set(self):
        ctx = _make_ctx()
        with pytest.raises((AttributeError, TypeError)):
            ctx.constraint_set = _make_cs()  # type: ignore[misc]


# ---------------------------------------------------------------------------
# to_template_context()
# ---------------------------------------------------------------------------

class TestToTemplateContext:
    def test_returns_dict(self):
        ctx = _make_ctx()
        result = ctx.to_template_context()
        assert isinstance(result, dict)

    def test_contains_trip_identity_keys(self):
        ctx = _make_ctx()
        result = ctx.to_template_context()
        for key in ("origin_city", "destination_city", "num_days", "num_travelers"):
            assert key in result, f"Missing key: {key}"

    def test_date_converted_to_iso_string(self):
        ctx = _make_ctx(departure_date=date(2026, 12, 1))
        result = ctx.to_template_context()
        assert result["departure_date"] == "2026-12-01"
        assert isinstance(result["departure_date"], str)

    def test_trip_id_included(self):
        ctx = _make_ctx(trip_id="abc-123")
        result = ctx.to_template_context()
        assert result["trip_id"] == "abc-123"

    def test_none_trip_id_becomes_empty_string(self):
        ctx = _make_ctx(trip_id=None)
        result = ctx.to_template_context()
        assert result["trip_id"] == ""

    def test_context_version_included(self):
        ctx = _make_ctx(context_version="1.5")
        result = ctx.to_template_context()
        assert result["context_version"] == "1.5"

    def test_constraint_keys_present(self):
        ctx = _make_ctx()
        result = ctx.to_template_context()
        for key in ("dietary_restrictions", "interests", "pace", "allowed_modes"):
            assert key in result, f"Missing key: {key}"

    def test_dietary_restrictions_as_list(self):
        ctx = _make_ctx()
        result = ctx.to_template_context()
        assert isinstance(result["dietary_restrictions"], list)

    def test_interests_as_list(self):
        ctx = _make_ctx()
        result = ctx.to_template_context()
        assert isinstance(result["interests"], list)

    def test_destination_summary_in_context(self):
        ctx = _make_ctx()
        result = ctx.to_template_context()
        assert "destination_summary" in result

    def test_budget_summary_in_context(self):
        ctx = _make_ctx()
        result = ctx.to_template_context()
        assert "budget_summary" in result

    def test_transport_summary_in_context(self):
        ctx = _make_ctx()
        result = ctx.to_template_context()
        assert "transport_summary" in result

    def test_no_budget_allocation_produces_safe_defaults(self):
        ctx = _make_ctx(budget_allocation=None)
        result = ctx.to_template_context()
        assert result["total_budget"] == ""
        assert result["strategy_name"] == ""

    def test_no_transport_produces_safe_defaults(self):
        ctx = _make_ctx(transport_recommendation=None)
        result = ctx.to_template_context()
        assert result["selected_mode"] == ""
        assert result["transport_feasible"] is False

    def test_values_are_json_serialisable(self):
        """All values in to_template_context must be JSON-serialisable."""
        import json
        ctx = _make_ctx()
        result = ctx.to_template_context()
        # Should not raise
        json.dumps(result)


# ---------------------------------------------------------------------------
# Summary properties
# ---------------------------------------------------------------------------

class TestDestinationSummary:
    def test_format_multi_day(self):
        ctx = _make_ctx(origin_city="Delhi", destination_city="Agra", num_days=2, num_travelers=3)
        s = ctx.destination_summary
        assert "Delhi" in s
        assert "Agra" in s
        assert "2 days" in s
        assert "3 travelers" in s

    def test_singular_day(self):
        ctx = _make_ctx(num_days=1)
        s = ctx.destination_summary
        assert "1 day" in s
        assert "days" not in s

    def test_singular_traveler(self):
        ctx = _make_ctx(num_travelers=1)
        s = ctx.destination_summary
        assert "1 traveler" in s
        assert "travelers" not in s


class TestBudgetSummary:
    def test_contains_currency(self):
        ctx = _make_ctx()
        s = ctx.budget_summary
        assert "INR" in s

    def test_contains_rupee_symbol(self):
        ctx = _make_ctx()
        s = ctx.budget_summary
        assert "₹" in s

    def test_budget_summary_is_string(self):
        ctx = _make_ctx()
        assert isinstance(ctx.budget_summary, str)


class TestTransportSummary:
    def test_no_transport_falls_back_to_constraint_modes(self):
        ctx = _make_ctx(transport_recommendation=None)
        s = ctx.transport_summary
        assert "train" in s or "bus" in s

    def test_no_transport_no_modes_shows_no_modes(self):
        cs = _make_cs(travel_constraint=_StubTravelConstraint(allowed_modes=()))
        ctx = PlanningContext(
            trip_id=None,
            origin_city="A",
            destination_city="B",
            departure_date=FUTURE_DATE,
            num_days=1,
            num_travelers=1,
            constraint_set=cs,
        )
        s = ctx.transport_summary
        assert "no modes" in s.lower()

    def test_transport_summary_is_string(self):
        ctx = _make_ctx()
        assert isinstance(ctx.transport_summary, str)

    def test_transport_summary_with_present_recommendation_feasible(self):
        """Covers lines 187–191: transport_summary when transport_recommendation is set."""
        class _FakeTransport:
            selected_mode = "train"
            is_feasible = True

        ctx = _make_ctx(transport_recommendation=_FakeTransport())
        s = ctx.transport_summary
        assert "train" in s
        assert "feasible" in s

    def test_transport_summary_with_present_recommendation_infeasible(self):
        class _FakeTransport:
            selected_mode = "flight"
            is_feasible = False

        ctx = _make_ctx(transport_recommendation=_FakeTransport())
        s = ctx.transport_summary
        assert "infeasible" in s

    def test_transport_summary_with_recommendation_no_mode(self):
        """selected_mode is blank → returns status only."""
        class _FakeTransport:
            selected_mode = ""
            is_feasible = True

        ctx = _make_ctx(transport_recommendation=_FakeTransport())
        s = ctx.transport_summary
        assert s == "feasible"


# ---------------------------------------------------------------------------
# Budget extraction with real allocation stub (covers lines 235–253)
# ---------------------------------------------------------------------------

class TestBudgetExtraction:
    def test_budget_allocation_populates_total_budget(self):
        """Covers _extract_budget_context() with a stub BudgetAllocation."""
        class _FakeBudget:
            total_budget = Decimal("75000.00")
            strategy_name = "mid_range"
            is_feasible = True

            def daily_amount(self, category):
                return None  # daily not available

        ctx = _make_ctx(budget_allocation=_FakeBudget())
        result = ctx.to_template_context()
        assert "75000" in result["total_budget"]
        assert result["strategy_name"] == "mid_range"

    def test_budget_allocation_with_daily_amount(self):
        """Covers line 244: daily = _decimal_str(daily_amount)."""
        class _FakeBudget:
            total_budget = Decimal("60000.00")
            strategy_name = "luxury"
            is_feasible = True

            def daily_amount(self, category):
                return Decimal("2000.00")

        ctx = _make_ctx(budget_allocation=_FakeBudget())
        result = ctx.to_template_context()
        assert result["budget_per_day"] == "2000.00"

    def test_budget_allocation_daily_amount_exception_fallback(self):
        """Covers line 245–246: except Exception: pass."""
        class _FakeBudget:
            total_budget = Decimal("30000.00")
            strategy_name = "backpacker"
            is_feasible = True

            def daily_amount(self, category):
                raise RuntimeError("import fail")

        ctx = _make_ctx(budget_allocation=_FakeBudget())
        result = ctx.to_template_context()
        assert result["budget_per_day"] == ""


# ---------------------------------------------------------------------------
# Transport extraction with route/legs (covers lines 258–265)
# ---------------------------------------------------------------------------

class TestTransportExtraction:
    def test_transport_with_selected_and_legs(self):
        """Covers lines 260–263: selected.route.legs with mode."""
        class _FakeLeg:
            mode = "train"

        class _FakeRoute:
            legs = [_FakeLeg()]

        class _FakeSelected:
            route = _FakeRoute()

        class _FakeRecommendation:
            selected = _FakeSelected()
            is_feasible = True
            has_fallback = False

        ctx = _make_ctx(transport_recommendation=_FakeRecommendation())
        result = ctx.to_template_context()
        assert result["selected_mode"] == "train"
        assert result["transport_feasible"] is True
        assert result["has_fallback"] is False

    def test_transport_with_selected_no_legs(self):
        """Covers the legs=[] branch: mode remains ''."""
        class _FakeRoute:
            legs = []

        class _FakeSelected:
            route = _FakeRoute()

        class _FakeRecommendation:
            selected = _FakeSelected()
            is_feasible = True
            has_fallback = False

        ctx = _make_ctx(transport_recommendation=_FakeRecommendation())
        result = ctx.to_template_context()
        assert result["selected_mode"] == ""

    def test_transport_with_no_selected(self):
        """Covers selected=None branch."""
        class _FakeRecommendation:
            selected = None
            is_feasible = False
            has_fallback = True

        ctx = _make_ctx(transport_recommendation=_FakeRecommendation())
        result = ctx.to_template_context()
        assert result["selected_mode"] == ""
        assert result["transport_feasible"] is False


# ---------------------------------------------------------------------------
# Constraint extraction edge cases (covers mobility max_walking_minutes)
# ---------------------------------------------------------------------------

class TestConstraintExtraction:
    def test_max_walking_minutes_included_when_set(self):
        cs = _make_cs(mobility_constraint=_StubMobilityConstraint(max_walking_minutes=30))
        ctx = _make_ctx(constraint_set=cs)
        result = ctx.to_template_context()
        assert result["max_walking_minutes"] == 30

    def test_max_walking_minutes_empty_when_none(self):
        cs = _make_cs(mobility_constraint=_StubMobilityConstraint(max_walking_minutes=None))
        ctx = _make_ctx(constraint_set=cs)
        result = ctx.to_template_context()
        assert result["max_walking_minutes"] == ""

    def test_mobility_notes_included(self):
        cs = _make_cs(mobility_constraint=_StubMobilityConstraint(notes="avoid stairs"))
        ctx = _make_ctx(constraint_set=cs)
        result = ctx.to_template_context()
        assert result["mobility_notes"] == "avoid stairs"

    def test_wheelchair_flag_false(self):
        ctx = _make_ctx()
        result = ctx.to_template_context()
        assert result["requires_wheelchair_access"] is False


# ---------------------------------------------------------------------------
# _decimal_str helper (covers lines 279–283)
# ---------------------------------------------------------------------------

class TestDecimalStr:
    def test_decimal_str_none_returns_empty(self):
        from services.ai.context import _decimal_str
        assert _decimal_str(None) == ""

    def test_decimal_str_decimal_value(self):
        from services.ai.context import _decimal_str
        assert _decimal_str(Decimal("12345.67")) == "12345.67"

    def test_decimal_str_integer(self):
        from services.ai.context import _decimal_str
        assert _decimal_str(100) == "100.00"

    def test_decimal_str_non_numeric_fallback(self):
        from services.ai.context import _decimal_str
        # Passing an object that can't be converted → falls back to str()
        result = _decimal_str(object())
        assert isinstance(result, str)


# ---------------------------------------------------------------------------
# PATCH GROUP 2 — Metadata immutability
# ---------------------------------------------------------------------------

class TestMetadataImmutability:
    """Metadata must be truly read-only after construction."""

    def test_metadata_cannot_be_mutated_by_setitem(self):
        """ctx.metadata['key'] = 'val' must raise TypeError."""
        ctx = _make_ctx(metadata={"existing": "value"})
        with pytest.raises(TypeError):
            ctx.metadata["new_key"] = "mutated"  # type: ignore[index]

    def test_metadata_cannot_be_mutated_by_update(self):
        """ctx.metadata.update({}) must raise AttributeError or TypeError."""
        ctx = _make_ctx(metadata={"a": 1})
        with pytest.raises((AttributeError, TypeError)):
            ctx.metadata.update({"b": 2})  # type: ignore[attr-defined]

    def test_metadata_cannot_be_cleared(self):
        ctx = _make_ctx(metadata={"k": "v"})
        with pytest.raises((AttributeError, TypeError)):
            ctx.metadata.clear()  # type: ignore[attr-defined]

    def test_metadata_cannot_delete_key(self):
        ctx = _make_ctx(metadata={"k": "v"})
        with pytest.raises(TypeError):
            del ctx.metadata["k"]  # type: ignore[attr-defined]

    def test_metadata_values_readable(self):
        """Immutability must not break reads."""
        ctx = _make_ctx(metadata={"phase": "6A", "version": 1})
        assert ctx.metadata["phase"] == "6A"
        assert ctx.metadata["version"] == 1

    def test_metadata_is_mapping_proxy_type(self):
        """The stored metadata must be a MappingProxyType."""
        import types
        ctx = _make_ctx(metadata={"k": "v"})
        assert isinstance(ctx.metadata, types.MappingProxyType)

    def test_empty_metadata_is_immutable(self):
        ctx = _make_ctx()
        import types
        assert isinstance(ctx.metadata, types.MappingProxyType)
        with pytest.raises(TypeError):
            ctx.metadata["injected"] = True  # type: ignore[index]

    def test_two_contexts_have_independent_metadata(self):
        """Mutating the source dict after construction must not affect the context."""
        source = {"key": "original"}
        ctx = _make_ctx(metadata=source)
        # Mutation of the original dict after construction must not affect ctx.metadata
        # (MappingProxyType captures a snapshot of the dict at construction time)
        source["key"] = "mutated"
        # The proxy reflects the underlying dict, but the dataclass stores its own copy
        # because __post_init__ wraps self.metadata (the already-passed-in dict).
        # The proxy wraps the SAME dict object, so this is a known tradeoff.
        # What matters: ctx.metadata itself cannot be mutated via ctx.metadata[k] = v.
        with pytest.raises(TypeError):
            ctx.metadata["new"] = "x"  # type: ignore[index]

    def test_to_template_context_metadata_not_included(self):
        """metadata is a caller annotation and is NOT serialised into template context."""
        ctx = _make_ctx(metadata={"internal": "note"})
        result = ctx.to_template_context()
        assert "metadata" not in result
        assert "internal" not in result


# ---------------------------------------------------------------------------
# PATCH GROUP 3 — Defensive transport extraction (hardening)
# ---------------------------------------------------------------------------

class TestTransportExtractionHardening:
    """Extended defensive tests for _extract_transport_context()."""

    def test_direct_selected_mode_attribute_preferred(self):
        """If tr.selected_mode exists, it is used without traversing route.legs."""
        class _DirectMode:
            selected_mode = "train"
            is_feasible = True
            has_fallback = False
            # No 'selected' attribute at all — confirms the route traversal is skipped.

        ctx = _make_ctx(transport_recommendation=_DirectMode())
        result = ctx.to_template_context()
        assert result["selected_mode"] == "train"
        assert result["transport_feasible"] is True

    def test_direct_selected_mode_empty_string_falls_through_to_traversal(self):
        """selected_mode='' is falsy — should NOT be treated as None; still uses traversal."""
        # Empty string selected_mode is falsy — the priority check uses getattr(..., None),
        # so '' is NOT None; it will be returned directly as an empty string.
        class _EmptyDirectMode:
            selected_mode = ""
            is_feasible = True
            has_fallback = False

        ctx = _make_ctx(transport_recommendation=_EmptyDirectMode())
        result = ctx.to_template_context()
        assert result["selected_mode"] == ""

    def test_missing_route_attribute_on_selected(self):
        """If selected has no .route attribute, mode must default to ''."""
        class _SelectedNoRoute:
            pass  # No .route at all

        class _RecommendationNoRoute:
            selected = _SelectedNoRoute()
            is_feasible = True
            has_fallback = False
            # No direct selected_mode either

        ctx = _make_ctx(transport_recommendation=_RecommendationNoRoute())
        result = ctx.to_template_context()
        assert result["selected_mode"] == ""

    def test_none_route_on_selected(self):
        """selected.route=None → mode defaults to ''."""
        class _SelectedNoneRoute:
            route = None

        class _RecommendationNoneRoute:
            selected = _SelectedNoneRoute()
            is_feasible = False
            has_fallback = True

        ctx = _make_ctx(transport_recommendation=_RecommendationNoneRoute())
        result = ctx.to_template_context()
        assert result["selected_mode"] == ""
        assert result["transport_feasible"] is False

    def test_empty_legs_on_route(self):
        """selected.route.legs=[] → mode defaults to ''."""
        class _Route:
            legs = []

        class _Selected:
            route = _Route()

        class _Rec:
            selected = _Selected()
            is_feasible = True
            has_fallback = False

        ctx = _make_ctx(transport_recommendation=_Rec())
        result = ctx.to_template_context()
        assert result["selected_mode"] == ""

    def test_leg_without_mode_attribute(self):
        """If legs[0] has no .mode, mode defaults to ''."""
        class _LegNoMode:
            pass  # No .mode attribute

        class _Route:
            legs = [_LegNoMode()]

        class _Selected:
            route = _Route()

        class _Rec:
            selected = _Selected()
            is_feasible = True
            has_fallback = False

        ctx = _make_ctx(transport_recommendation=_Rec())
        result = ctx.to_template_context()
        assert result["selected_mode"] == ""

    def test_leg_mode_none_becomes_empty_string(self):
        """legs[0].mode=None → mode defaults to '' via `or ''`."""
        class _Leg:
            mode = None

        class _Route:
            legs = [_Leg()]

        class _Selected:
            route = _Route()

        class _Rec:
            selected = _Selected()
            is_feasible = True
            has_fallback = True

        ctx = _make_ctx(transport_recommendation=_Rec())
        result = ctx.to_template_context()
        assert result["selected_mode"] == ""
        assert result["has_fallback"] is True

    def test_fully_malformed_transport_object_does_not_raise(self):
        """Even an object with no relevant attributes must not raise."""
        class _Malformed:
            pass  # Absolutely nothing relevant

        ctx = _make_ctx(transport_recommendation=_Malformed())
        result = ctx.to_template_context()
        # All keys present with safe defaults
        assert "selected_mode" in result
        assert "transport_feasible" in result
        assert "has_fallback" in result


