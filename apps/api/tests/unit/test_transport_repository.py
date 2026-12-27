"""
Tests for TransportRepository.

Tests the fan-out, deduplication, prefix-based routing,
and sync utility filter methods.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock
from datetime import time

import pytest
import pytest_asyncio

from services.transport.domain import TransportLeg, TransportRoute
from services.transport.providers.base import TransportProvider
from services.transport.providers.seed_provider import SeedTransportProvider
from repositories.transport_repository import TransportRepository


TRAVEL_DATE = date(2026, 12, 1)


# ---------------------------------------------------------------------------
# Route factory
# ---------------------------------------------------------------------------

def make_route(
    route_id: str,
    origin: str = "Delhi",
    destination: str = "Mumbai",
    mode: str = "train",
    price: Decimal = Decimal("2000"),
) -> TransportRoute:
    leg = TransportLeg(
        origin=origin,
        destination=destination,
        mode=mode,
        departure_time=time(6, 0),
        arrival_time=time(22, 0),
        duration_minutes=960,
        operator="Indian Railways",
        service_number="12951",
        vehicle_class="3A",
        price=price,
    )
    return TransportRoute(
        route_id=route_id,
        origin=origin,
        destination=destination,
        mode=mode,
        legs=[leg],
        total_price=price,
        total_duration_minutes=960,
        departure_time=time(6, 0),
        arrival_time=time(22, 0),
        comfort_score=0.75,
        provider_name=route_id.split(":")[0],
        operator="Indian Railways",
        service_name="Test Express",
        service_number="12951",
        vehicle_class="3A",
        is_direct=True,
    )


# ---------------------------------------------------------------------------
# Mock provider factory
# ---------------------------------------------------------------------------

def make_mock_provider(
    name: str,
    modes: list[str],
    routes: list[TransportRoute],
) -> TransportProvider:
    provider = MagicMock(spec=TransportProvider)
    provider.provider_name = name
    provider.supported_modes = modes
    provider.search_routes = AsyncMock(return_value=routes)
    # get_route returns the matching route from the list
    async def _get_route(route_id: str):
        for r in routes:
            if r.route_id == route_id:
                return r
        return None
    provider.get_route = _get_route
    return provider


# ---------------------------------------------------------------------------
# Fan-out tests
# ---------------------------------------------------------------------------

class TestSearchRoutesAggregation:
    @pytest.mark.asyncio
    async def test_single_provider_returns_routes(self):
        route = make_route("p1:r1")
        provider = make_mock_provider("p1", ["train"], [route])
        repo = TransportRepository([provider])
        results = await repo.search_routes("Delhi", "Mumbai", TRAVEL_DATE)
        assert len(results) == 1
        assert results[0].route_id == "p1:r1"

    @pytest.mark.asyncio
    async def test_multiple_providers_merged(self):
        r1 = make_route("p1:r1")
        r2 = make_route("p2:r2")
        p1 = make_mock_provider("p1", ["train"], [r1])
        p2 = make_mock_provider("p2", ["flight"], [r2])
        repo = TransportRepository([p1, p2])
        results = await repo.search_routes("Delhi", "Mumbai", TRAVEL_DATE)
        ids = {r.route_id for r in results}
        assert "p1:r1" in ids
        assert "p2:r2" in ids

    @pytest.mark.asyncio
    async def test_deduplication_by_route_id(self):
        """Both providers return the same route_id — should appear only once."""
        r1 = make_route("shared:r1")
        p1 = make_mock_provider("shared", ["train"], [r1])
        p2 = make_mock_provider("shared2", ["train"], [r1])
        repo = TransportRepository([p1, p2])
        results = await repo.search_routes("Delhi", "Mumbai", TRAVEL_DATE)
        assert len([r for r in results if r.route_id == "shared:r1"]) == 1

    @pytest.mark.asyncio
    async def test_mode_filter_skips_incompatible_provider(self):
        r1 = make_route("train_p:r1", mode="train")
        r2 = make_route("flight_p:r2", mode="flight")
        train_p = make_mock_provider("train_p", ["train"], [r1])
        flight_p = make_mock_provider("flight_p", ["flight"], [r2])
        repo = TransportRepository([train_p, flight_p])
        results = await repo.search_routes("Delhi", "Mumbai", TRAVEL_DATE, modes=["train"])
        # flight provider should be skipped
        assert all(r.mode == "train" for r in results)

    @pytest.mark.asyncio
    async def test_provider_failure_isolated(self):
        """A failing provider should not prevent results from other providers."""
        r1 = make_route("good_p:r1")
        good_p = make_mock_provider("good_p", ["train"], [r1])
        bad_p = make_mock_provider("bad_p", ["train"], [])
        bad_p.search_routes = AsyncMock(side_effect=RuntimeError("Provider down"))
        repo = TransportRepository([good_p, bad_p])
        results = await repo.search_routes("Delhi", "Mumbai", TRAVEL_DATE)
        assert len(results) == 1

    @pytest.mark.asyncio
    async def test_no_providers_returns_empty(self):
        repo = TransportRepository([])
        results = await repo.search_routes("Delhi", "Mumbai", TRAVEL_DATE)
        assert results == []


# ---------------------------------------------------------------------------
# get_route tests
# ---------------------------------------------------------------------------

class TestGetRoute:
    @pytest.mark.asyncio
    async def test_routes_to_correct_provider(self):
        r1 = make_route("p1:r1")
        p1 = make_mock_provider("p1", ["train"], [r1])
        repo = TransportRepository([p1])
        result = await repo.get_route("p1:r1")
        assert result is not None
        assert result.route_id == "p1:r1"

    @pytest.mark.asyncio
    async def test_unknown_provider_returns_none(self):
        repo = TransportRepository([])
        result = await repo.get_route("unknown:r1")
        assert result is None

    @pytest.mark.asyncio
    async def test_invalid_route_id_no_prefix_returns_none(self):
        repo = TransportRepository([])
        result = await repo.get_route("no_colon_here")
        assert result is None

    @pytest.mark.asyncio
    async def test_seed_provider_get_route_integration(self):
        """Integration test using real SeedTransportProvider."""
        provider = SeedTransportProvider()
        repo = TransportRepository([provider])
        result = await repo.get_route("seed:train_DEL_MUM_001")
        assert result is not None
        assert result.mode == "train"


# ---------------------------------------------------------------------------
# Sync filter utilities
# ---------------------------------------------------------------------------

class TestFilterByMode:
    def test_filters_correctly(self):
        routes = [
            make_route("p:r1", mode="train"),
            make_route("p:r2", mode="flight"),
            make_route("p:r3", mode="bus"),
        ]
        result = TransportRepository.filter_by_mode(routes, ["train"])
        assert len(result) == 1
        assert result[0].mode == "train"

    def test_multiple_modes(self):
        routes = [
            make_route("p:r1", mode="train"),
            make_route("p:r2", mode="flight"),
            make_route("p:r3", mode="bus"),
        ]
        result = TransportRepository.filter_by_mode(routes, ["train", "flight"])
        assert len(result) == 2

    def test_empty_list(self):
        assert TransportRepository.filter_by_mode([], ["train"]) == []


class TestFilterByBudget:
    def test_filters_over_budget(self):
        routes = [
            make_route("p:r1", price=Decimal("1000")),
            make_route("p:r2", price=Decimal("5000")),
            make_route("p:r3", price=Decimal("3000")),
        ]
        result = TransportRepository.filter_by_budget(routes, Decimal("3000"))
        assert len(result) == 2
        assert all(r.total_price <= Decimal("3000") for r in result)

    def test_all_within_budget(self):
        routes = [make_route("p:r1", price=Decimal("500"))]
        result = TransportRepository.filter_by_budget(routes, Decimal("5000"))
        assert len(result) == 1

    def test_none_within_budget(self):
        routes = [make_route("p:r1", price=Decimal("10000"))]
        result = TransportRepository.filter_by_budget(routes, Decimal("500"))
        assert len(result) == 0


class TestFilterOvernight:
    def _make_overnight_route(self, route_id: str) -> TransportRoute:
        """Departure 22:00, arrival 06:00 next day — classic overnight."""
        leg = TransportLeg(
            origin="Delhi", destination="Mumbai", mode="train",
            departure_time=time(22, 0), arrival_time=time(6, 0),
            duration_minutes=480, operator="IR", service_number="001",
            vehicle_class="SL", price=Decimal("800"),
        )
        return TransportRoute(
            route_id=route_id, origin="Delhi", destination="Mumbai", mode="train",
            legs=[leg], total_price=Decimal("800"), total_duration_minutes=480,
            departure_time=time(22, 0), arrival_time=time(6, 0),
            comfort_score=0.5, provider_name="seed",
            operator="IR", service_name="Night Express", service_number="001",
            vehicle_class="SL", is_direct=True,
        )

    def _make_daytime_route(self, route_id: str) -> TransportRoute:
        return make_route(route_id)

    def test_exclude_overnight(self):
        overnight = self._make_overnight_route("p:o1")
        daytime = self._make_daytime_route("p:d1")
        result = TransportRepository.filter_overnight([overnight, daytime], exclude=True)
        assert len(result) == 1
        assert result[0].route_id == "p:d1"

    def test_select_only_overnight(self):
        overnight = self._make_overnight_route("p:o1")
        daytime = self._make_daytime_route("p:d1")
        result = TransportRepository.filter_overnight([overnight, daytime], exclude=False)
        assert len(result) == 1
        assert result[0].route_id == "p:o1"
