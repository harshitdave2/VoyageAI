"""
Tests for TripRequest validation rules.

Covers:
  - Date past/future validation
  - Return date after departure validation
  - num_days auto-computation from return_date
  - Max trip days enforcement
  - Budget feasibility floor
  - City self-loop detection
  - Currency validation
  - Traveler count bounds
  - Preferences propagation
"""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from schemas.constants import (
    MAX_TRAVELERS,
    MAX_TRIP_DAYS,
    MIN_DAILY_BUDGET_PER_PERSON,
    MIN_TRAVELERS,
)
from schemas.enums import AccommodationStyle, TravelerPace, TransportMode
from schemas.preferences import TravelerPreferences
from schemas.trip import TripRequest


def _future(days: int = 30) -> date:
    return date.today() + timedelta(days=days)


def _base_prefs(**overrides) -> TravelerPreferences:
    defaults = dict(transport_modes=[TransportMode.TRAIN])
    defaults.update(overrides)
    return TravelerPreferences(**defaults)


def _base_trip(**overrides) -> dict:
    defaults = dict(
        origin_city="Delhi",
        destination_city="Mumbai",
        departure_date=_future(30),
        num_days=4,
        total_budget=Decimal("25000"),
        preferences=_base_prefs(),
    )
    defaults.update(overrides)
    return defaults


# ---------------------------------------------------------------------------
# Route validation
# ---------------------------------------------------------------------------

class TestCityValidation:
    def test_same_city_raises(self):
        with pytest.raises(ValidationError, match="cannot be the same"):
            TripRequest(**_base_trip(origin_city="Delhi", destination_city="Delhi"))

    def test_case_insensitive_same_city(self):
        with pytest.raises(ValidationError, match="cannot be the same"):
            TripRequest(**_base_trip(origin_city="mumbai", destination_city="MUMBAI"))

    def test_city_name_is_title_cased(self):
        trip = TripRequest(**_base_trip(origin_city="new delhi", destination_city="Mumbai"))
        assert trip.origin_city == "New Delhi"

    def test_different_cities_accepted(self):
        trip = TripRequest(**_base_trip())
        assert trip.origin_city == "Delhi"
        assert trip.destination_city == "Mumbai"


# ---------------------------------------------------------------------------
# Date validation
# ---------------------------------------------------------------------------

class TestDateValidation:
    def test_past_departure_raises(self):
        with pytest.raises(ValidationError, match="cannot be in the past"):
            TripRequest(**_base_trip(departure_date=date.today() - timedelta(days=1)))

    def test_today_departure_accepted(self):
        trip = TripRequest(**_base_trip(departure_date=date.today()))
        assert trip.departure_date == date.today()

    def test_return_before_departure_raises(self):
        dep = _future(10)
        with pytest.raises(ValidationError, match="must be after"):
            TripRequest(**_base_trip(
                departure_date=dep,
                return_date=dep - timedelta(days=1),
                num_days=4,
            ))

    def test_return_same_day_as_departure_raises(self):
        dep = _future(10)
        with pytest.raises(ValidationError, match="must be after"):
            TripRequest(**_base_trip(departure_date=dep, return_date=dep, num_days=1))

    def test_num_days_auto_computed_from_return_date(self):
        dep = _future(10)
        ret = dep + timedelta(days=7)
        trip = TripRequest(**_base_trip(
            departure_date=dep, return_date=ret, num_days=99  # ignored
        ))
        assert trip.num_days == 7

    def test_trip_exceeding_max_days_raises(self):
        dep = _future(10)
        ret = dep + timedelta(days=MAX_TRIP_DAYS + 1)
        with pytest.raises(ValidationError, match="exceeds the maximum"):
            TripRequest(**_base_trip(departure_date=dep, return_date=ret, num_days=5))


# ---------------------------------------------------------------------------
# Budget feasibility
# ---------------------------------------------------------------------------

class TestBudgetFeasibility:
    def test_budget_below_floor_raises(self):
        # 4 days × 1 traveler × ₹500 = ₹2000 minimum
        with pytest.raises(ValidationError, match="insufficient"):
            TripRequest(**_base_trip(total_budget=Decimal("1999"), num_days=4))

    def test_budget_exactly_at_floor_accepted(self):
        min_budget = MIN_DAILY_BUDGET_PER_PERSON * 4  # 4 days, 1 traveler
        trip = TripRequest(**_base_trip(total_budget=min_budget, num_days=4))
        assert trip.total_budget == min_budget

    def test_multi_traveler_floor_scales(self):
        # 2 travelers × 4 days × ₹500 = ₹4000
        with pytest.raises(ValidationError, match="insufficient"):
            TripRequest(**_base_trip(
                total_budget=Decimal("3999"), num_days=4, num_travelers=2
            ))

    def test_valid_multi_traveler_budget(self):
        trip = TripRequest(**_base_trip(
            total_budget=Decimal("50000"), num_days=4, num_travelers=2
        ))
        assert trip.num_travelers == 2


# ---------------------------------------------------------------------------
# Traveler count
# ---------------------------------------------------------------------------

class TestTravelerCount:
    def test_zero_travelers_raises(self):
        with pytest.raises(ValidationError):
            TripRequest(**_base_trip(num_travelers=0))

    def test_exceeding_max_travelers_raises(self):
        with pytest.raises(ValidationError):
            TripRequest(**_base_trip(num_travelers=MAX_TRAVELERS + 1, total_budget=Decimal("500000")))

    def test_max_travelers_accepted(self):
        trip = TripRequest(**_base_trip(num_travelers=MAX_TRAVELERS, total_budget=Decimal("500000")))
        assert trip.num_travelers == MAX_TRAVELERS


# ---------------------------------------------------------------------------
# Currency
# ---------------------------------------------------------------------------

class TestCurrencyValidation:
    def test_valid_currency(self):
        trip = TripRequest(**_base_trip(currency="INR"))
        assert trip.currency == "INR"

    def test_unsupported_currency_raises(self):
        with pytest.raises(ValidationError, match="Unsupported currency"):
            TripRequest(**_base_trip(currency="XYZ"))
