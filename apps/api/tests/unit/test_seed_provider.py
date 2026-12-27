"""
Tests for SeedTransportProvider.

No I/O, no database. SeedTransportProvider is entirely in-memory.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
import pytest_asyncio

from services.transport.domain import TransportRoute
from services.transport.providers.seed_provider import SeedTransportProvider
from db.seeds.transport_seed_data import SUPPORTED_CITIES


TRAVEL_DATE = date(2026, 12, 1)


@pytest.fixture
def provider() -> SeedTransportProvider:
    return SeedTransportProvider()


# ---------------------------------------------------------------------------
# Provider metadata
# ---------------------------------------------------------------------------

class TestProviderMetadata:
    def test_provider_name(self, provider):
        assert provider.provider_name == "seed"

    def test_supported_modes(self, provider):
        modes = provider.supported_modes
        assert "train" in modes
        assert "bus" in modes
        assert "flight" in modes

    def test_supported_cities_coverage(self):
        assert "Delhi" in SUPPORTED_CITIES
        assert "Mumbai" in SUPPORTED_CITIES
        assert "Goa" in SUPPORTED_CITIES
        assert "Jaipur" in SUPPORTED_CITIES
        assert "Munnar" in SUPPORTED_CITIES


# ---------------------------------------------------------------------------
# search_routes — known city pairs
# ---------------------------------------------------------------------------

class TestSearchRoutes:
    @pytest.mark.asyncio
    async def test_delhi_mumbai_returns_routes(self, provider):
        routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE)
        assert len(routes) > 0

    @pytest.mark.asyncio
    async def test_mumbai_delhi_returns_routes(self, provider):
        """Reverse direction should return results from auto-generated reverse routes."""
        routes = await provider.search_routes("Mumbai", "Delhi", TRAVEL_DATE)
        assert len(routes) > 0

    @pytest.mark.asyncio
    async def test_delhi_goa_returns_routes(self, provider):
        routes = await provider.search_routes("Delhi", "Goa", TRAVEL_DATE)
        assert len(routes) > 0

    @pytest.mark.asyncio
    async def test_mumbai_goa_returns_routes(self, provider):
        routes = await provider.search_routes("Mumbai", "Goa", TRAVEL_DATE)
        assert len(routes) > 0

    @pytest.mark.asyncio
    async def test_jaipur_mumbai_returns_routes(self, provider):
        routes = await provider.search_routes("Jaipur", "Mumbai", TRAVEL_DATE)
        assert len(routes) > 0

    @pytest.mark.asyncio
    async def test_delhi_jaipur_returns_routes(self, provider):
        routes = await provider.search_routes("Delhi", "Jaipur", TRAVEL_DATE)
        assert len(routes) > 0

    @pytest.mark.asyncio
    async def test_unknown_city_returns_empty(self, provider):
        routes = await provider.search_routes("Atlantis", "Mumbai", TRAVEL_DATE)
        assert routes == []

    @pytest.mark.asyncio
    async def test_unknown_destination_returns_empty(self, provider):
        routes = await provider.search_routes("Delhi", "Narnia", TRAVEL_DATE)
        assert routes == []

    @pytest.mark.asyncio
    async def test_same_city_returns_empty(self, provider):
        routes = await provider.search_routes("Mumbai", "Mumbai", TRAVEL_DATE)
        assert routes == []

    @pytest.mark.asyncio
    async def test_routes_are_transporroute_instances(self, provider):
        routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE)
        for r in routes:
            assert isinstance(r, TransportRoute)


# ---------------------------------------------------------------------------
# Case-insensitive city matching
# ---------------------------------------------------------------------------

class TestCityNormalization:
    @pytest.mark.asyncio
    async def test_lowercase_city(self, provider):
        routes = await provider.search_routes("delhi", "mumbai", TRAVEL_DATE)
        assert len(routes) > 0

    @pytest.mark.asyncio
    async def test_mixed_case_city(self, provider):
        routes = await provider.search_routes("DELHI", "GOA", TRAVEL_DATE)
        assert len(routes) > 0

    @pytest.mark.asyncio
    async def test_city_alias_bombay(self, provider):
        routes = await provider.search_routes("Delhi", "Bombay", TRAVEL_DATE)
        assert len(routes) > 0

    @pytest.mark.asyncio
    async def test_city_alias_new_delhi(self, provider):
        routes = await provider.search_routes("New Delhi", "Goa", TRAVEL_DATE)
        assert len(routes) > 0

    @pytest.mark.asyncio
    async def test_city_alias_panaji(self, provider):
        routes = await provider.search_routes("Mumbai", "Panaji", TRAVEL_DATE)
        assert len(routes) > 0


# ---------------------------------------------------------------------------
# Mode filtering
# ---------------------------------------------------------------------------

class TestModeFiltering:
    @pytest.mark.asyncio
    async def test_train_only_no_flights(self, provider):
        routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE, modes=["train"])
        assert all(r.mode == "train" for r in routes)
        assert len(routes) > 0

    @pytest.mark.asyncio
    async def test_flight_only_no_trains(self, provider):
        routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE, modes=["flight"])
        assert all(r.mode == "flight" for r in routes)
        assert len(routes) > 0

    @pytest.mark.asyncio
    async def test_bus_only(self, provider):
        routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE, modes=["bus"])
        assert all(r.mode == "bus" for r in routes)

    @pytest.mark.asyncio
    async def test_multiple_modes_filter(self, provider):
        routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE, modes=["train", "flight"])
        modes_found = {r.mode for r in routes}
        assert modes_found.issubset({"train", "flight"})

    @pytest.mark.asyncio
    async def test_none_modes_returns_all(self, provider):
        all_routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE, modes=None)
        train_routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE, modes=["train"])
        flight_routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE, modes=["flight"])
        assert len(all_routes) >= len(train_routes) + len(flight_routes)


# ---------------------------------------------------------------------------
# Route data integrity
# ---------------------------------------------------------------------------

class TestRouteDataIntegrity:
    @pytest.mark.asyncio
    async def test_route_ids_have_seed_prefix(self, provider):
        routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE)
        for r in routes:
            assert r.route_id.startswith("seed:")

    @pytest.mark.asyncio
    async def test_routes_have_correct_origin_destination(self, provider):
        routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE)
        for r in routes:
            assert r.origin == "Delhi"
            assert r.destination == "Mumbai"

    @pytest.mark.asyncio
    async def test_prices_are_positive(self, provider):
        routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE)
        for r in routes:
            assert r.total_price > 0

    @pytest.mark.asyncio
    async def test_comfort_scores_in_range(self, provider):
        routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE)
        for r in routes:
            assert 0.0 <= r.comfort_score <= 1.0

    @pytest.mark.asyncio
    async def test_duration_minutes_positive(self, provider):
        routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE)
        for r in routes:
            assert r.total_duration_minutes > 0

    @pytest.mark.asyncio
    async def test_legs_not_empty(self, provider):
        routes = await provider.search_routes("Delhi", "Mumbai", TRAVEL_DATE)
        for r in routes:
            assert len(r.legs) >= 1

    @pytest.mark.asyncio
    async def test_date_ignored_same_results(self, provider):
        """Seed provider is date-agnostic — results identical for any date."""
        routes_1 = await provider.search_routes("Delhi", "Mumbai", date(2026, 1, 1))
        routes_2 = await provider.search_routes("Delhi", "Mumbai", date(2026, 12, 31))
        assert len(routes_1) == len(routes_2)


# ---------------------------------------------------------------------------
# get_route
# ---------------------------------------------------------------------------

class TestGetRoute:
    @pytest.mark.asyncio
    async def test_get_known_route(self, provider):
        route = await provider.get_route("seed:train_DEL_MUM_001")
        assert route is not None
        assert route.route_id == "seed:train_DEL_MUM_001"

    @pytest.mark.asyncio
    async def test_get_unknown_route_returns_none(self, provider):
        route = await provider.get_route("seed:does_not_exist")
        assert route is None

    @pytest.mark.asyncio
    async def test_get_reverse_route(self, provider):
        """Reverse routes use the rev_ prefix in their external_id."""
        route = await provider.get_route("seed:rev_train_DEL_MUM_001")
        assert route is not None
        assert route.origin == "Mumbai"
        assert route.destination == "Delhi"


# ---------------------------------------------------------------------------
# estimate_cost / estimate_duration
# ---------------------------------------------------------------------------

class TestEstimates:
    def test_estimate_cost_known_route(self, provider):
        cost = provider.estimate_cost("Delhi", "Mumbai", "train")
        assert cost is not None
        assert isinstance(cost, Decimal)
        assert cost > 0

    def test_estimate_cost_unknown_city(self, provider):
        cost = provider.estimate_cost("Atlantis", "Mumbai", "train")
        assert cost is None

    def test_estimate_cost_unsupported_mode(self, provider):
        cost = provider.estimate_cost("Delhi", "Jaipur", "ferry")
        assert cost is None

    def test_estimate_cost_returns_cheapest(self, provider):
        """estimate_cost should return the minimum price among all matching routes."""
        from db.seeds.transport_seed_data import DELHI_MUMBAI
        train_prices = [s.price for s in DELHI_MUMBAI if s.mode == "train"]
        expected_min = min(train_prices)
        actual = provider.estimate_cost("Delhi", "Mumbai", "train")
        assert actual == expected_min

    def test_estimate_duration_known_route(self, provider):
        duration = provider.estimate_duration("Delhi", "Mumbai", "flight")
        assert duration is not None
        assert isinstance(duration, int)
        assert duration > 0

    def test_estimate_duration_unknown_city(self, provider):
        duration = provider.estimate_duration("Atlantis", "Mumbai", "flight")
        assert duration is None

    def test_estimate_duration_returns_fastest(self, provider):
        """estimate_duration should return the minimum duration among matching routes."""
        from db.seeds.transport_seed_data import DELHI_MUMBAI
        flight_durations = [s.duration_minutes for s in DELHI_MUMBAI if s.mode == "flight"]
        expected_min = min(flight_durations)
        actual = provider.estimate_duration("Delhi", "Mumbai", "flight")
        assert actual == expected_min
