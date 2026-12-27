"""
API-level tests for transport endpoints — Phase 5A.

Tests:
  GET /api/v1/transport/search
  GET /api/v1/transport/recommendations

Transport endpoints use SeedTransportProvider (no DB dependency).
We still override get_db/get_redis for completeness (other middleware may use them).
"""

from __future__ import annotations

from datetime import date
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import AsyncMock, MagicMock

from dependencies import get_db, get_redis
from main import app


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

async def _mock_db() -> AsyncGenerator[AsyncSession, None]:
    session = AsyncMock(spec=AsyncSession)
    session.execute = AsyncMock(return_value=MagicMock())
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    session.commit = AsyncMock()
    session.flush = AsyncMock()
    session.add = MagicMock()
    yield session


async def _mock_redis():
    client = AsyncMock()
    client.ping = AsyncMock(return_value=True)
    client.aclose = AsyncMock()
    yield client


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    app.dependency_overrides[get_db] = _mock_db
    app.dependency_overrides[get_redis] = _mock_redis
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


TRAVEL_DATE = "2026-12-01"
BASE_SEARCH = "/api/v1/transport/search"
BASE_RECO = "/api/v1/transport/recommendations"


# ---------------------------------------------------------------------------
# GET /transport/search — basic smoke tests
# ---------------------------------------------------------------------------

class TestTransportSearchEndpoint:
    @pytest.mark.asyncio
    async def test_valid_request_returns_200(self, client):
        resp = await client.get(
            BASE_SEARCH,
            params={"origin": "Delhi", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_response_shape(self, client):
        resp = await client.get(
            BASE_SEARCH,
            params={"origin": "Delhi", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        data = resp.json()
        assert "routes" in data
        assert "total" in data
        assert "origin" in data
        assert "destination" in data
        assert "travel_date" in data
        assert "query_context" in data

    @pytest.mark.asyncio
    async def test_known_city_pair_returns_routes(self, client):
        resp = await client.get(
            BASE_SEARCH,
            params={"origin": "Delhi", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] > 0
        assert len(data["routes"]) > 0

    @pytest.mark.asyncio
    async def test_route_item_shape(self, client):
        resp = await client.get(
            BASE_SEARCH,
            params={"origin": "Delhi", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        route = resp.json()["routes"][0]
        required_fields = [
            "route_id", "origin", "destination", "mode", "operator",
            "service_name", "service_number", "vehicle_class",
            "departure_time", "arrival_time", "total_duration_minutes",
            "total_price", "comfort_score", "is_direct", "availability",
        ]
        for field in required_fields:
            assert field in route, f"Missing field: {field}"

    @pytest.mark.asyncio
    async def test_unknown_city_returns_200_with_empty_routes(self, client):
        resp = await client.get(
            BASE_SEARCH,
            params={"origin": "Atlantis", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        assert resp.status_code == 200
        assert resp.json()["total"] == 0
        assert resp.json()["routes"] == []

    @pytest.mark.asyncio
    async def test_missing_origin_returns_422(self, client):
        resp = await client.get(
            BASE_SEARCH,
            params={"destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_missing_destination_returns_422(self, client):
        resp = await client.get(
            BASE_SEARCH,
            params={"origin": "Delhi", "travel_date": TRAVEL_DATE},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_missing_travel_date_returns_422(self, client):
        resp = await client.get(
            BASE_SEARCH,
            params={"origin": "Delhi", "destination": "Mumbai"},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_mode_filter_train_only(self, client):
        resp = await client.get(
            BASE_SEARCH,
            params={
                "origin": "Delhi",
                "destination": "Mumbai",
                "travel_date": TRAVEL_DATE,
                "transport_mode": "train",
            },
        )
        assert resp.status_code == 200
        for route in resp.json()["routes"]:
            assert route["mode"] == "train"

    @pytest.mark.asyncio
    async def test_mode_filter_flight_only(self, client):
        resp = await client.get(
            BASE_SEARCH,
            params={
                "origin": "Delhi",
                "destination": "Goa",
                "travel_date": TRAVEL_DATE,
                "transport_mode": "flight",
            },
        )
        assert resp.status_code == 200
        for route in resp.json()["routes"]:
            assert route["mode"] == "flight"

    @pytest.mark.asyncio
    async def test_case_insensitive_city(self, client):
        resp = await client.get(
            BASE_SEARCH,
            params={"origin": "delhi", "destination": "mumbai", "travel_date": TRAVEL_DATE},
        )
        assert resp.status_code == 200
        assert resp.json()["total"] > 0

    @pytest.mark.asyncio
    async def test_total_matches_routes_length(self, client):
        resp = await client.get(
            BASE_SEARCH,
            params={"origin": "Delhi", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        data = resp.json()
        assert data["total"] == len(data["routes"])


# ---------------------------------------------------------------------------
# GET /transport/recommendations
# ---------------------------------------------------------------------------

class TestTransportRecommendationsEndpoint:
    @pytest.mark.asyncio
    async def test_valid_request_returns_200(self, client):
        resp = await client.get(
            BASE_RECO,
            params={"origin": "Delhi", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_response_shape(self, client):
        resp = await client.get(
            BASE_RECO,
            params={"origin": "Delhi", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        data = resp.json()
        assert "selected" in data
        assert "alternatives" in data
        assert "all_recommendations" in data
        assert "fallback_note" in data
        assert "route_count" in data
        assert "result_count" in data
        assert "query_context" in data

    @pytest.mark.asyncio
    async def test_selected_not_null_for_known_pair(self, client):
        resp = await client.get(
            BASE_RECO,
            params={"origin": "Delhi", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        data = resp.json()
        assert data["selected"] is not None

    @pytest.mark.asyncio
    async def test_scored_route_shape(self, client):
        resp = await client.get(
            BASE_RECO,
            params={"origin": "Delhi", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        selected = resp.json()["selected"]
        assert "score" in selected
        assert "score_breakdown" in selected
        assert "reason" in selected
        assert "is_fallback" in selected
        assert 0.0 <= selected["score"] <= 1.0

    @pytest.mark.asyncio
    async def test_score_breakdown_has_all_dimensions(self, client):
        resp = await client.get(
            BASE_RECO,
            params={"origin": "Delhi", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        breakdown = resp.json()["selected"]["score_breakdown"]
        expected = ["cost", "duration", "comfort", "departure_time", "arrival_time", "directness"]
        for dim in expected:
            assert dim in breakdown, f"Missing dimension: {dim}"

    @pytest.mark.asyncio
    async def test_alternatives_present(self, client):
        resp = await client.get(
            BASE_RECO,
            params={"origin": "Delhi", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        data = resp.json()
        assert isinstance(data["alternatives"], list)
        assert len(data["alternatives"]) > 0

    @pytest.mark.asyncio
    async def test_selected_score_highest(self, client):
        resp = await client.get(
            BASE_RECO,
            params={"origin": "Delhi", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        data = resp.json()
        selected_score = data["selected"]["score"]
        for alt in data["alternatives"]:
            assert selected_score >= alt["score"]

    @pytest.mark.asyncio
    async def test_missing_origin_returns_422(self, client):
        resp = await client.get(
            BASE_RECO,
            params={"destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_missing_destination_returns_422(self, client):
        resp = await client.get(
            BASE_RECO,
            params={"origin": "Delhi", "travel_date": TRAVEL_DATE},
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_unknown_city_returns_200_null_selected(self, client):
        resp = await client.get(
            BASE_RECO,
            params={"origin": "Narnia", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        assert resp.status_code == 200
        assert resp.json()["selected"] is None

    @pytest.mark.asyncio
    async def test_with_budget_param(self, client):
        resp = await client.get(
            BASE_RECO,
            params={
                "origin": "Delhi",
                "destination": "Mumbai",
                "travel_date": TRAVEL_DATE,
                "budget": 5000,
            },
        )
        assert resp.status_code == 200
        assert resp.json()["query_context"]["budget"] == 5000.0

    @pytest.mark.asyncio
    async def test_zero_budget_returns_422(self, client):
        resp = await client.get(
            BASE_RECO,
            params={
                "origin": "Delhi",
                "destination": "Mumbai",
                "travel_date": TRAVEL_DATE,
                "budget": 0,
            },
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_mode_filter_flight_returns_flights(self, client):
        resp = await client.get(
            BASE_RECO,
            params={
                "origin": "Delhi",
                "destination": "Goa",
                "travel_date": TRAVEL_DATE,
                "transport_mode": "flight",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        if data["selected"]:
            assert data["selected"]["mode"] == "flight"

    @pytest.mark.asyncio
    async def test_fallback_triggered_sparse_mode(self, client):
        """Mumbai→Munnar has no trains — fallback should activate."""
        resp = await client.get(
            BASE_RECO,
            params={
                "origin": "Mumbai",
                "destination": "Munnar",
                "travel_date": TRAVEL_DATE,
                "transport_mode": "train",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["fallback_note"] is not None

    @pytest.mark.asyncio
    async def test_departure_time_window_accepted(self, client):
        resp = await client.get(
            BASE_RECO,
            params={
                "origin": "Delhi",
                "destination": "Mumbai",
                "travel_date": TRAVEL_DATE,
                "departure_earliest": "06:00",
                "departure_latest": "10:00",
            },
        )
        assert resp.status_code == 200
        ctx = resp.json()["query_context"]
        assert "departure_window" in ctx

    @pytest.mark.asyncio
    async def test_avoid_overnight_param(self, client):
        resp = await client.get(
            BASE_RECO,
            params={
                "origin": "Delhi",
                "destination": "Mumbai",
                "travel_date": TRAVEL_DATE,
                "avoid_overnight": True,
            },
        )
        assert resp.status_code == 200
        assert resp.json()["query_context"].get("avoid_overnight") is True

    @pytest.mark.asyncio
    async def test_reason_non_empty(self, client):
        resp = await client.get(
            BASE_RECO,
            params={"origin": "Delhi", "destination": "Mumbai", "travel_date": TRAVEL_DATE},
        )
        selected = resp.json()["selected"]
        if selected:
            assert len(selected["reason"]) > 0

    @pytest.mark.asyncio
    async def test_max_duration_minutes_param(self, client):
        resp = await client.get(
            BASE_RECO,
            params={
                "origin": "Delhi",
                "destination": "Mumbai",
                "travel_date": TRAVEL_DATE,
                "max_duration_minutes": 200,
            },
        )
        assert resp.status_code == 200
