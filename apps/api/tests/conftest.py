"""
pytest configuration and shared fixtures — Phase 3.

Fixture layers:
  1. mock_db / mock_redis — lightweight mocks (no infrastructure required)
     Used by: unit tests for services, basic API smoke tests.

  2. db_session / async_client — uses an in-memory SQLite or testcontainer.
     Not yet wired up (requires testcontainers; see TODO below).
     Unit tests use mocked repositories instead.

  3. auth_headers / authenticated_client — user + JWT for protected routes.
"""

import uuid
from datetime import datetime, timezone
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parents[1] / ".env.test", override=True)
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from api.exceptions import AppException
from dependencies import get_db, get_redis
from main import app
from models import User


# ---------------------------------------------------------------------------
# Infrastructure mocks (no real DB / Redis required)
# ---------------------------------------------------------------------------

async def _mock_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield a mock AsyncSession that simulates a working database."""
    session = AsyncMock(spec=AsyncSession)
    session.execute = AsyncMock(return_value=MagicMock())
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    session.commit = AsyncMock()
    session.flush = AsyncMock()
    session.refresh = AsyncMock()
    yield session


async def _mock_redis():
    """Yield a mock Redis client that simulates a working cache."""
    client = AsyncMock()
    client.ping = AsyncMock(return_value=True)
    client.aclose = AsyncMock()
    yield client


# ---------------------------------------------------------------------------
# Test user factory
# ---------------------------------------------------------------------------

def make_user(
    *,
    user_id: uuid.UUID | None = None,
    email: str = "test@example.com",
    full_name: str = "Test User",
    role: str = "user",
    is_active: bool = True,
    is_verified: bool = True,
    hashed_password: str = "$2b$12$fakehash",
) -> User:
    """
    Build a mock User ORM object for use in tests.

    Does NOT touch the database — creates an in-memory Python object.
    """
    user = MagicMock(spec=User)
    user.id = user_id or uuid.uuid4()
    user.email = email
    user.full_name = full_name
    user.avatar_url = None
    user.role = role
    user.is_active = is_active
    user.is_verified = is_verified
    user.hashed_password = hashed_password
    user.oauth_provider = None
    user.oauth_provider_id = None
    user.deleted_at = None
    user.created_at = datetime.now(tz=timezone.utc)
    user.updated_at = datetime.now(tz=timezone.utc)
    user.last_login_at = None
    return user


# ---------------------------------------------------------------------------
# HTTP client fixtures
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """
    Async HTTP client with mocked DB and Redis.

    Use this for tests that don't need real auth or real database state.
    """
    app.dependency_overrides[get_db] = _mock_db
    app.dependency_overrides[get_redis] = _mock_redis

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def authenticated_client(client: AsyncClient) -> AsyncGenerator[AsyncClient, None]:
    """
    Async HTTP client pre-authenticated with a test user JWT.

    The access token is generated directly (not via the login endpoint)
    to avoid any real database dependency.
    """
    from utils.jwt import create_access_token
    from dependencies.auth import get_current_user

    test_user = make_user()

    # Override get_current_user to return our test user without DB lookup
    async def _mock_get_current_user() -> User:
        return test_user

    app.dependency_overrides[get_current_user] = _mock_get_current_user
    app.dependency_overrides[get_db] = _mock_db
    app.dependency_overrides[get_redis] = _mock_redis

    access_token = create_access_token(user_id=test_user.id, role=test_user.role)
    client.headers.update({"Authorization": f"Bearer {access_token}"})

    yield client, test_user

    app.dependency_overrides.clear()
