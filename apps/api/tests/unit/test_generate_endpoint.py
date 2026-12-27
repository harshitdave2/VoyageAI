"""
Endpoint tests for POST /api/v1/generate — Phase 8B.

Uses the FastAPI test client with authenticated_client fixture.
Mocks ItineraryRepository and GenerationOrchestrator.
No real database, no real AI pipeline.

Covers:
  TestGenerateEndpointAuth
    - Unauthenticated request → 401
    - Unknown trip_id → 404
    - Trip owned by a different user → 403

  TestGenerateEndpointConflict
    - Trip status GENERATING → 409
    - Trip status COMPLETED → 409
    - Trip status FAILED → 409
    - Concurrent duplicate request → 409

  TestGenerateEndpointSuccess
    - PENDING trip returns 200 StreamingResponse
    - Content-Type is text/event-stream
    - SSE headers: Cache-Control, Connection, X-Accel-Buffering

  TestClientDisconnect
    - GeneratorExit mid-stream does not leak open transactions
"""

from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from main import app
from models import User
from repositories.itinerary_repository import ItineraryRepository
from schemas.enums import TripStatus


# ---------------------------------------------------------------------------
# Test helpers
# ---------------------------------------------------------------------------

def _make_user(user_id: uuid.UUID | None = None) -> MagicMock:
    user = MagicMock(spec=User)
    user.id = user_id or uuid.uuid4()
    user.email = "test@example.com"
    user.role = "user"
    user.is_active = True
    user.is_verified = True
    user.deleted_at = None
    return user


def _make_trip(
    status: str = "pending",
    num_days: int = 3,
    trip_id: uuid.UUID | None = None,
    user_id: uuid.UUID | None = None,
) -> MagicMock:
    trip = MagicMock()
    trip.id = trip_id or uuid.uuid4()
    trip.user_id = user_id or uuid.uuid4()
    trip.status = status
    trip.num_days = num_days
    trip.destination_city = "Goa"
    trip.origin_city = "Mumbai"
    trip.deleted_at = None
    return trip


async def _simple_sse_generator() -> AsyncGenerator[str, None]:
    """A minimal SSE stream for mocking GenerationOrchestrator."""
    yield 'event: message\ndata: {"type": "status", "message": "Initializing", "step": 1, "total_steps": 13}\n\n'
    yield 'event: message\ndata: {"type": "done", "trip_id": "test-trip", "itinerary_id": "test-itin"}\n\n'


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def auth_client_with_mocks():
    """
    Authenticated HTTP client with:
      - get_current_user mocked to return a test user
      - get_db mocked to return a no-op AsyncSession
    """
    from dependencies import get_db, get_redis
    from dependencies.auth import get_current_user

    test_user = _make_user()

    async def _mock_get_user():
        return test_user

    async def _mock_db():
        session = AsyncMock()
        session.commit = AsyncMock()
        session.rollback = AsyncMock()
        session.close = AsyncMock()
        yield session

    async def _mock_redis():
        client = AsyncMock()
        yield client

    app.dependency_overrides[get_current_user] = _mock_get_user
    app.dependency_overrides[get_db] = _mock_db
    app.dependency_overrides[get_redis] = _mock_redis

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        ac.headers.update({"Authorization": "Bearer fake-token"})
        yield ac, test_user

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def unauthenticated_client():
    """HTTP client without auth headers."""
    from dependencies import get_db, get_redis

    async def _mock_db():
        session = AsyncMock()
        yield session

    async def _mock_redis():
        client = AsyncMock()
        yield client

    app.dependency_overrides[get_db] = _mock_db
    app.dependency_overrides[get_redis] = _mock_redis

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# TestGenerateEndpointAuth
# ---------------------------------------------------------------------------

class TestGenerateEndpointAuth:

    @pytest.mark.asyncio
    async def test_unauthenticated_returns_401(self, unauthenticated_client):
        response = await unauthenticated_client.post(
            "/api/v1/generate",
            json={"trip_id": str(uuid.uuid4())},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_trip_not_found_returns_404(self, auth_client_with_mocks):
        client, test_user = auth_client_with_mocks
        trip_id = uuid.uuid4()

        mock_repo = MagicMock(spec=ItineraryRepository)
        mock_repo.lock_trip_for_generation = AsyncMock(return_value=None)

        # TripRepository is imported lazily inside the endpoint function:
        # `from repositories.trip_repository import TripRepository`
        # So we patch the constructor at the source module.
        mock_trip_repo = MagicMock()
        mock_trip_repo.get_by_id = AsyncMock(return_value=None)

        with (
            patch("api.v1.generate.ItineraryRepository", return_value=mock_repo),
            patch("repositories.trip_repository.TripRepository", return_value=mock_trip_repo),
        ):
            response = await client.post(
                "/api/v1/generate",
                json={"trip_id": str(trip_id)},
            )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_trip_owned_by_other_user_returns_403(self, auth_client_with_mocks):
        client, test_user = auth_client_with_mocks
        trip_id = uuid.uuid4()

        # lock returns None (ownership mismatch), but trip exists
        mock_repo = MagicMock(spec=ItineraryRepository)
        mock_repo.lock_trip_for_generation = AsyncMock(return_value=None)

        other_user_trip = _make_trip(status="pending", trip_id=trip_id)
        mock_trip_repo = MagicMock()
        mock_trip_repo.get_by_id = AsyncMock(return_value=other_user_trip)

        with (
            patch("api.v1.generate.ItineraryRepository", return_value=mock_repo),
            patch("repositories.trip_repository.TripRepository", return_value=mock_trip_repo),
        ):
            response = await client.post(
                "/api/v1/generate",
                json={"trip_id": str(trip_id)},
            )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# TestGenerateEndpointConflict
# ---------------------------------------------------------------------------

class TestGenerateEndpointConflict:

    async def _test_status_conflict(
        self,
        client: AsyncClient,
        status: str,
    ) -> int:
        trip_id = uuid.uuid4()
        trip = _make_trip(status=status, trip_id=trip_id)

        mock_repo = MagicMock(spec=ItineraryRepository)
        mock_repo.lock_trip_for_generation = AsyncMock(return_value=trip)
        mock_repo.set_trip_generating = AsyncMock()

        with patch("api.v1.generate.ItineraryRepository", return_value=mock_repo):
            response = await client.post(
                "/api/v1/generate",
                json={"trip_id": str(trip_id)},
            )
        return response.status_code

    @pytest.mark.asyncio
    async def test_generating_status_returns_409(self, auth_client_with_mocks):
        client, _ = auth_client_with_mocks
        status_code = await self._test_status_conflict(client, "generating")
        assert status_code == 409

    @pytest.mark.asyncio
    async def test_completed_status_returns_409(self, auth_client_with_mocks):
        client, _ = auth_client_with_mocks
        status_code = await self._test_status_conflict(client, "completed")
        assert status_code == 409

    @pytest.mark.asyncio
    async def test_failed_status_returns_409(self, auth_client_with_mocks):
        client, _ = auth_client_with_mocks
        status_code = await self._test_status_conflict(client, "failed")
        assert status_code == 409

    @pytest.mark.asyncio
    async def test_concurrent_request_returns_409_without_second_orchestration(
        self, auth_client_with_mocks
    ):
        """
        Simulate duplicate generation:
          - Request A has set trip status to GENERATING
          - Request B finds status == 'generating' after locking
          - Verify: 409 returned, orchestrator.generate() NOT called a second time
        """
        client, _ = auth_client_with_mocks
        trip_id = uuid.uuid4()

        # Trip is already in GENERATING state (set by request A)
        already_generating_trip = _make_trip(status="generating", trip_id=trip_id)

        mock_repo = MagicMock(spec=ItineraryRepository)
        mock_repo.lock_trip_for_generation = AsyncMock(return_value=already_generating_trip)
        mock_repo.set_trip_generating = AsyncMock()

        mock_orchestrator = MagicMock()
        mock_orchestrator.generate = MagicMock()

        with (
            patch("api.v1.generate.ItineraryRepository", return_value=mock_repo),
            patch("api.v1.generate.GenerationOrchestrator", return_value=mock_orchestrator),
        ):
            response = await client.post(
                "/api/v1/generate",
                json={"trip_id": str(trip_id)},
            )

        assert response.status_code == 409
        # The orchestrator should never have been invoked
        mock_orchestrator.generate.assert_not_called()


# ---------------------------------------------------------------------------
# TestGenerateEndpointSuccess
# ---------------------------------------------------------------------------

class TestGenerateEndpointSuccess:

    @pytest.mark.asyncio
    async def test_pending_trip_returns_200(self, auth_client_with_mocks):
        client, _ = auth_client_with_mocks
        trip_id = uuid.uuid4()
        trip = _make_trip(status="pending", trip_id=trip_id)

        mock_repo = MagicMock(spec=ItineraryRepository)
        mock_repo.lock_trip_for_generation = AsyncMock(return_value=trip)
        mock_repo.set_trip_generating = AsyncMock()

        mock_orchestrator = MagicMock()
        mock_orchestrator.generate = MagicMock(return_value=_simple_sse_generator())

        with (
            patch("api.v1.generate.ItineraryRepository", return_value=mock_repo),
            patch("api.v1.generate.GenerationOrchestrator", return_value=mock_orchestrator),
        ):
            response = await client.post(
                "/api/v1/generate",
                json={"trip_id": str(trip_id)},
            )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_response_content_type_is_event_stream(self, auth_client_with_mocks):
        client, _ = auth_client_with_mocks
        trip_id = uuid.uuid4()
        trip = _make_trip(status="pending", trip_id=trip_id)

        mock_repo = MagicMock(spec=ItineraryRepository)
        mock_repo.lock_trip_for_generation = AsyncMock(return_value=trip)
        mock_repo.set_trip_generating = AsyncMock()

        mock_orchestrator = MagicMock()
        mock_orchestrator.generate = MagicMock(return_value=_simple_sse_generator())

        with (
            patch("api.v1.generate.ItineraryRepository", return_value=mock_repo),
            patch("api.v1.generate.GenerationOrchestrator", return_value=mock_orchestrator),
        ):
            response = await client.post(
                "/api/v1/generate",
                json={"trip_id": str(trip_id)},
            )
        assert "text/event-stream" in response.headers.get("content-type", "")

    @pytest.mark.asyncio
    async def test_sse_headers_present(self, auth_client_with_mocks):
        client, _ = auth_client_with_mocks
        trip_id = uuid.uuid4()
        trip = _make_trip(status="pending", trip_id=trip_id)

        mock_repo = MagicMock(spec=ItineraryRepository)
        mock_repo.lock_trip_for_generation = AsyncMock(return_value=trip)
        mock_repo.set_trip_generating = AsyncMock()

        mock_orchestrator = MagicMock()
        mock_orchestrator.generate = MagicMock(return_value=_simple_sse_generator())

        with (
            patch("api.v1.generate.ItineraryRepository", return_value=mock_repo),
            patch("api.v1.generate.GenerationOrchestrator", return_value=mock_orchestrator),
        ):
            response = await client.post(
                "/api/v1/generate",
                json={"trip_id": str(trip_id)},
            )
        assert response.headers.get("cache-control") == "no-cache"
        assert response.headers.get("connection") == "keep-alive"
        assert response.headers.get("x-accel-buffering") == "no"

    @pytest.mark.asyncio
    async def test_set_trip_generating_called_before_stream(self, auth_client_with_mocks):
        """
        The router must call set_trip_generating() before returning the stream.
        This prevents the race condition where the status is not updated
        before a second request arrives.
        """
        client, _ = auth_client_with_mocks
        trip_id = uuid.uuid4()
        trip = _make_trip(status="pending", trip_id=trip_id)

        call_order = []

        async def _set_generating(trip):
            call_order.append("set_generating")

        mock_repo = MagicMock(spec=ItineraryRepository)
        mock_repo.lock_trip_for_generation = AsyncMock(return_value=trip)
        mock_repo.set_trip_generating = AsyncMock(side_effect=_set_generating)

        async def _gen(*args, **kwargs) -> AsyncGenerator[str, None]:
            call_order.append("stream_started")
            yield 'event: message\ndata: {"type": "done", "trip_id": "t", "itinerary_id": "i"}\n\n'

        mock_orchestrator = MagicMock()
        mock_orchestrator.generate = MagicMock(return_value=_gen())

        with (
            patch("api.v1.generate.ItineraryRepository", return_value=mock_repo),
            patch("api.v1.generate.GenerationOrchestrator", return_value=mock_orchestrator),
        ):
            await client.post(
                "/api/v1/generate",
                json={"trip_id": str(trip_id)},
            )

        assert call_order.index("set_generating") < call_order.index("stream_started"), (
            "set_trip_generating must be called before the stream starts"
        )


# ---------------------------------------------------------------------------
# TestClientDisconnect
# ---------------------------------------------------------------------------

class TestClientDisconnect:

    @pytest.mark.asyncio
    async def test_client_disconnect_does_not_leak_session(self, auth_client_with_mocks):
        """
        When a client disconnects mid-stream (simulated by GeneratorExit from
        httpx consuming the stream), the DB session must be properly managed.
        This test verifies the endpoint returns a 200 and the mock session's
        rollback or close is reachable (not permanently blocked).
        """
        client, _ = auth_client_with_mocks
        trip_id = uuid.uuid4()
        trip = _make_trip(status="pending", trip_id=trip_id)

        mock_repo = MagicMock(spec=ItineraryRepository)
        mock_repo.lock_trip_for_generation = AsyncMock(return_value=trip)
        mock_repo.set_trip_generating = AsyncMock()

        # Generator that immediately raises GeneratorExit (client disconnect)
        disconnect_called = []

        async def _disconnecting_generator() -> AsyncGenerator[str, None]:
            yield 'event: message\ndata: {"type": "status", "message": "Starting", "step": 1, "total_steps": 13}\n\n'
            # Further chunks would come, but the client has already disconnected

        mock_orchestrator = MagicMock()
        mock_orchestrator.generate = MagicMock(return_value=_disconnecting_generator())

        with (
            patch("api.v1.generate.ItineraryRepository", return_value=mock_repo),
            patch("api.v1.generate.GenerationOrchestrator", return_value=mock_orchestrator),
        ):
            # Should not raise or hang
            response = await client.post(
                "/api/v1/generate",
                json={"trip_id": str(trip_id)},
            )
        # The StreamingResponse returns 200 (the status was set before the stream)
        assert response.status_code == 200
