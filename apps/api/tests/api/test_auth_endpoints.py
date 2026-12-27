"""
API tests for auth endpoints.

Tests the full HTTP request/response cycle with mocked services.
No real DB or Redis required.
"""

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient

from api.exceptions import AuthenticationError, InvalidTokenError, UserAlreadyExistsError
from dependencies import get_db, get_redis
from main import app
from tests.conftest import make_user
from utils.jwt import create_access_token


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

async def _mock_db():
    session = AsyncMock()
    session.commit = AsyncMock()
    session.flush = AsyncMock()
    session.refresh = AsyncMock()
    yield session


async def _mock_redis():
    client = AsyncMock()
    client.ping = AsyncMock(return_value=True)
    client.aclose = AsyncMock()
    yield client


@pytest.fixture
def valid_register_payload():
    return {
        "email": "newuser@example.com",
        "password": "SecurePass1",
        "full_name": "New User",
    }


@pytest.fixture
def valid_login_payload():
    return {
        "email": "testuser@example.com",
        "password": "MyPassword1",
    }


@pytest.fixture
def test_user():
    return make_user(email="testuser@example.com")


# ---------------------------------------------------------------------------
# POST /auth/register
# ---------------------------------------------------------------------------

class TestRegisterEndpoint:
    async def test_register_success_returns_201(
        self, valid_register_payload, test_user
    ):
        access_token = create_access_token(user_id=test_user.id, role="user")
        from config import settings
        mock_service = AsyncMock()
        mock_service.register = AsyncMock(
            return_value=(test_user, access_token, "refresh_plaintext_token")
        )

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch(
                "api.v1.auth.AuthService",
                return_value=mock_service,
            ):
                response = await client.post(
                    "/api/v1/auth/register",
                    json=valid_register_payload,
                )

        app.dependency_overrides.clear()

        assert response.status_code == 201
        body = response.json()
        assert "access_token" in body
        assert "refresh_token" in body
        assert body["token_type"] == "bearer"
        assert "user" in body
        assert body["user"]["email"] == test_user.email

    async def test_register_duplicate_email_returns_409(self, valid_register_payload):
        mock_service = AsyncMock()
        mock_service.register = AsyncMock(side_effect=UserAlreadyExistsError())

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.auth.AuthService", return_value=mock_service):
                response = await client.post(
                    "/api/v1/auth/register",
                    json=valid_register_payload,
                )

        app.dependency_overrides.clear()
        assert response.status_code == 409
        assert response.json()["code"] == "EMAIL_TAKEN"

    async def test_register_weak_password_returns_422(self):
        """Password without uppercase should fail Pydantic validation."""
        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "test@example.com",
                    "password": "weakpassword",  # no uppercase, no digit
                    "full_name": "Test User",
                },
            )

        app.dependency_overrides.clear()
        assert response.status_code == 422

    async def test_register_invalid_email_returns_422(self):
        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "not-an-email",
                    "password": "SecurePass1",
                    "full_name": "Test",
                },
            )

        app.dependency_overrides.clear()
        assert response.status_code == 422


# ---------------------------------------------------------------------------
# POST /auth/login
# ---------------------------------------------------------------------------

class TestLoginEndpoint:
    async def test_login_success_returns_200(self, valid_login_payload, test_user):
        access_token = create_access_token(user_id=test_user.id, role="user")
        mock_service = AsyncMock()
        mock_service.login = AsyncMock(
            return_value=(test_user, access_token, "refresh_token_xyz")
        )

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.auth.AuthService", return_value=mock_service):
                response = await client.post(
                    "/api/v1/auth/login",
                    json=valid_login_payload,
                )

        app.dependency_overrides.clear()
        assert response.status_code == 200
        body = response.json()
        assert "access_token" in body
        assert body["token_type"] == "bearer"

    async def test_login_invalid_credentials_returns_401(self, valid_login_payload):
        mock_service = AsyncMock()
        mock_service.login = AsyncMock(
            side_effect=AuthenticationError("Invalid email or password.")
        )

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.auth.AuthService", return_value=mock_service):
                response = await client.post(
                    "/api/v1/auth/login",
                    json=valid_login_payload,
                )

        app.dependency_overrides.clear()
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# POST /auth/refresh
# ---------------------------------------------------------------------------

class TestRefreshEndpoint:
    async def test_refresh_valid_token_returns_200(self, test_user):
        new_access = create_access_token(user_id=test_user.id, role="user")
        mock_service = AsyncMock()
        mock_service.refresh_tokens = AsyncMock(
            return_value=(new_access, "new_refresh_token")
        )

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.auth.AuthService", return_value=mock_service):
                response = await client.post(
                    "/api/v1/auth/refresh",
                    json={"refresh_token": "valid_refresh_token"},
                )

        app.dependency_overrides.clear()
        assert response.status_code == 200
        body = response.json()
        assert body["access_token"] == new_access

    async def test_refresh_via_cookie_returns_200(self, test_user):
        new_access = create_access_token(user_id=test_user.id, role="user")
        mock_service = AsyncMock()
        mock_service.refresh_tokens = AsyncMock(
            return_value=(new_access, "new_refresh_token")
        )

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
            cookies={"refresh_token": "valid_cookie_token"},
        ) as client:
            with patch("api.v1.auth.AuthService", return_value=mock_service):
                response = await client.post(
                    "/api/v1/auth/refresh",
                    json={},
                )

        app.dependency_overrides.clear()
        assert response.status_code == 200
        body = response.json()
        assert body["access_token"] == new_access

    async def test_refresh_invalid_token_returns_401(self):
        mock_service = AsyncMock()
        mock_service.refresh_tokens = AsyncMock(
            side_effect=InvalidTokenError("Refresh token is invalid.")
        )

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.auth.AuthService", return_value=mock_service):
                response = await client.post(
                    "/api/v1/auth/refresh",
                    json={"refresh_token": "bad_token"},
                )

        app.dependency_overrides.clear()
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# POST /auth/logout
# ---------------------------------------------------------------------------

class TestLogoutEndpoint:
    async def test_logout_returns_204(self):
        mock_service = AsyncMock()
        mock_service.logout = AsyncMock(return_value=None)

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            with patch("api.v1.auth.AuthService", return_value=mock_service):
                response = await client.post(
                    "/api/v1/auth/logout",
                    json={"refresh_token": "some_token"},
                )

        app.dependency_overrides.clear()
        assert response.status_code == 204


# ---------------------------------------------------------------------------
# GET /auth/me
# ---------------------------------------------------------------------------

class TestMeEndpoint:
    async def test_me_authenticated_returns_200(self, test_user):
        from dependencies.auth import get_current_user

        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis
        app.dependency_overrides[get_current_user] = lambda: test_user

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.get("/api/v1/auth/me")

        app.dependency_overrides.clear()
        assert response.status_code == 200
        body = response.json()
        assert body["email"] == test_user.email
        assert "hashed_password" not in body

    async def test_me_unauthenticated_returns_401(self):
        app.dependency_overrides[get_db] = _mock_db
        app.dependency_overrides[get_redis] = _mock_redis

        async with AsyncClient(
            transport=__import__("httpx").ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.get("/api/v1/auth/me")

        app.dependency_overrides.clear()
        assert response.status_code == 401
