"""
API tests for profile endpoints.

Tests GET/PUT /profile with mocked services.
"""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient

from api.exceptions import ResourceNotFoundError
from dependencies import get_db, get_redis
from dependencies.auth import get_current_user
from main import app
from tests.conftest import make_user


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


def make_profile(user_id=None):
    profile = MagicMock()
    profile.id = uuid.uuid4()
    profile.user_id = user_id or uuid.uuid4()
    profile.dietary_restrictions = []
    profile.accommodation_style = "mid_range"
    profile.preferred_hotel_rating = None
    profile.pace = "moderate"
    profile.interests = ["photography", "heritage"]
    profile.mobility_requirements = []
    profile.preferred_transport = ["train"]
    profile.seat_class_preference = None
    profile.default_budget_currency = "INR"
    profile.default_daily_budget = None
    profile.home_city = "Mumbai"
    profile.home_city_code = "BOM"
    profile.created_at = datetime.now(tz=timezone.utc)
    profile.updated_at = datetime.now(tz=timezone.utc)
    return profile


@pytest.fixture
def test_user():
    return make_user()


# ---------------------------------------------------------------------------
# GET /profile
# ---------------------------------------------------------------------------

class TestGetProfile:
    async def test_get_profile_returns_200(self, test_user):
        profile = make_profile(user_id=test_user.id)
        mock_service = AsyncMock()
        mock_service.get_profile = AsyncMock(return_value=profile)

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.profile.ProfileService", return_value=mock_service):
                response = await client.get("/api/v1/profile")

        app.dependency_overrides.clear()
        assert response.status_code == 200
        body = response.json()
        assert body["home_city"] == "Mumbai"

    async def test_get_profile_not_created_returns_404(self, test_user):
        mock_service = AsyncMock()
        mock_service.get_profile = AsyncMock(side_effect=ResourceNotFoundError())

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.profile.ProfileService", return_value=mock_service):
                response = await client.get("/api/v1/profile")

        app.dependency_overrides.clear()
        assert response.status_code == 404

    async def test_get_profile_unauthenticated_returns_401(self):
        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.get("/api/v1/profile")

        app.dependency_overrides.clear()
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# PUT /profile
# ---------------------------------------------------------------------------

class TestUpdateProfile:
    async def test_put_profile_creates_profile(self, test_user):
        profile = make_profile(user_id=test_user.id)
        mock_service = AsyncMock()
        mock_service.upsert_profile = AsyncMock(return_value=profile)

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.profile.ProfileService", return_value=mock_service):
                response = await client.put(
                    "/api/v1/profile",
                    json={
                        "accommodation_style": "budget",
                        "interests": ["photography"],
                        "preferred_transport": ["train", "bus"],
                        "home_city": "Mumbai",
                    },
                )

        app.dependency_overrides.clear()
        assert response.status_code == 200

    async def test_put_profile_partial_update(self, test_user):
        """Only provided fields should be in the request body."""
        profile = make_profile(user_id=test_user.id)
        mock_service = AsyncMock()
        mock_service.upsert_profile = AsyncMock(return_value=profile)

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.profile.ProfileService", return_value=mock_service):
                response = await client.put(
                    "/api/v1/profile",
                    json={"home_city": "Delhi"},  # Only one field
                )

        app.dependency_overrides.clear()
        assert response.status_code == 200

    async def test_put_profile_unauthenticated_returns_401(self):
        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.put(
                "/api/v1/profile",
                json={"home_city": "Delhi"},
            )

        app.dependency_overrides.clear()
        assert response.status_code == 401
