"""
API tests for trip CRUD endpoints.

Tests the full HTTP request/response cycle with mocked services.
"""

import uuid
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient

from api.exceptions import ResourceNotFoundError, TripOwnershipError
from dependencies import get_db, get_redis
from dependencies.auth import get_current_user
from main import app
from tests.conftest import make_user
from tests.unit.test_trip_service import make_trip


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

async def _mock_db():
    session = AsyncMock()
    session.commit = AsyncMock()
    session.flush = AsyncMock()
    session.refresh = AsyncMock()
    yield session


async def _mock_redis():
    client = AsyncMock()
    client.aclose = AsyncMock()
    yield client


def valid_create_payload():
    tomorrow = date.today() + timedelta(days=10)
    return {
        "origin_city": "Mumbai",
        "destination_city": "Goa",
        "departure_date": tomorrow.isoformat(),
        "num_days": 5,
        "total_budget": "15000.00",
        "currency": "INR",
        "num_travelers": 2,
        "preferences": {
            "transport_modes": ["train"],
            "dietary": [],
            "interests": [],
            "pace": "moderate",
            "accommodation_style": "mid_range",
        },
    }


@pytest.fixture
def test_user():
    return make_user()


# ---------------------------------------------------------------------------
# POST /trips
# ---------------------------------------------------------------------------

class TestCreateTrip:
    async def test_create_trip_returns_201(self, test_user):
        trip = make_trip(user_id=test_user.id, status="pending")
        mock_service = AsyncMock()
        mock_service.create_trip = AsyncMock(return_value=trip)

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.trips.TripService", return_value=mock_service):
                response = await client.post(
                    "/api/v1/trips",
                    json=valid_create_payload(),
                )

        app.dependency_overrides.clear()
        assert response.status_code == 201
        body = response.json()
        assert "trip_id" in body
        assert body["status"] == "pending"

    async def test_create_trip_unauthenticated_returns_401(self):
        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.post(
                "/api/v1/trips",
                json=valid_create_payload(),
            )

        app.dependency_overrides.clear()
        assert response.status_code == 401

    async def test_create_trip_same_city_returns_422(self, test_user):
        """origin_city == destination_city should fail TripRequest validation."""
        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        payload = valid_create_payload()
        payload["destination_city"] = payload["origin_city"]  # Same city

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.post("/api/v1/trips", json=payload)

        app.dependency_overrides.clear()
        assert response.status_code == 422


# ---------------------------------------------------------------------------
# GET /trips
# ---------------------------------------------------------------------------

class TestListTrips:
    async def test_list_trips_returns_200(self, test_user):
        trips = [make_trip(user_id=test_user.id) for _ in range(3)]
        mock_service = AsyncMock()
        mock_service.list_trips = AsyncMock(return_value=(trips, 3))

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.trips.TripService", return_value=mock_service):
                response = await client.get("/api/v1/trips")

        app.dependency_overrides.clear()
        assert response.status_code == 200
        body = response.json()
        assert len(body["items"]) == 3
        assert body["meta"]["total"] == 3

    async def test_list_trips_empty_returns_200(self, test_user):
        mock_service = AsyncMock()
        mock_service.list_trips = AsyncMock(return_value=([], 0))

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.trips.TripService", return_value=mock_service):
                response = await client.get("/api/v1/trips")

        app.dependency_overrides.clear()
        assert response.status_code == 200
        assert response.json()["items"] == []

    async def test_list_trips_unauthenticated_returns_401(self):
        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.get("/api/v1/trips")

        app.dependency_overrides.clear()
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /trips/{id}
# ---------------------------------------------------------------------------

class TestGetTrip:
    async def test_get_own_trip_returns_200(self, test_user):
        trip = make_trip(user_id=test_user.id)
        mock_service = AsyncMock()
        mock_service.get_trip = AsyncMock(return_value=trip)

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.trips.TripService", return_value=mock_service):
                response = await client.get(f"/api/v1/trips/{trip.id}")

        app.dependency_overrides.clear()
        assert response.status_code == 200

    async def test_get_other_users_trip_returns_403(self, test_user):
        mock_service = AsyncMock()
        mock_service.get_trip = AsyncMock(side_effect=TripOwnershipError())

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.trips.TripService", return_value=mock_service):
                response = await client.get(f"/api/v1/trips/{uuid.uuid4()}")

        app.dependency_overrides.clear()
        assert response.status_code == 403
        assert response.json()["code"] == "TRIP_ACCESS_DENIED"

    async def test_get_nonexistent_trip_returns_404(self, test_user):
        mock_service = AsyncMock()
        mock_service.get_trip = AsyncMock(side_effect=ResourceNotFoundError())

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.trips.TripService", return_value=mock_service):
                response = await client.get(f"/api/v1/trips/{uuid.uuid4()}")

        app.dependency_overrides.clear()
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# PUT /trips/{id}
# ---------------------------------------------------------------------------

class TestUpdateTrip:
    async def test_update_trip_returns_200(self, test_user):
        trip = make_trip(user_id=test_user.id, status="pending")
        mock_service = AsyncMock()
        mock_service.update_trip = AsyncMock(return_value=trip)

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.trips.TripService", return_value=mock_service):
                response = await client.put(
                    f"/api/v1/trips/{trip.id}",
                    json={"num_travelers": 3},
                )

        app.dependency_overrides.clear()
        assert response.status_code == 200


# ---------------------------------------------------------------------------
# DELETE /trips/{id}
# ---------------------------------------------------------------------------

class TestDeleteTrip:
    async def test_delete_own_trip_returns_204(self, test_user):
        mock_service = AsyncMock()
        mock_service.delete_trip = AsyncMock(return_value=None)

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.trips.TripService", return_value=mock_service):
                response = await client.delete(f"/api/v1/trips/{uuid.uuid4()}")

        app.dependency_overrides.clear()
        assert response.status_code == 204

    async def test_delete_other_users_trip_returns_403(self, test_user):
        mock_service = AsyncMock()
        mock_service.delete_trip = AsyncMock(side_effect=TripOwnershipError())

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.trips.TripService", return_value=mock_service):
                response = await client.delete(f"/api/v1/trips/{uuid.uuid4()}")

        app.dependency_overrides.clear()
        assert response.status_code == 403
