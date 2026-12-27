"""
Unit tests for TripService.

Uses mocked repositories — no real DB needed.
"""

import uuid
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from api.exceptions import AuthorizationError, ResourceNotFoundError, TripOwnershipError
from services.trip_service import TripListParams, TripService
from tests.conftest import make_user


def make_trip(
    *,
    trip_id=None,
    user_id=None,
    status="pending",
    origin_city="Mumbai",
    destination_city="Goa",
) -> MagicMock:
    trip = MagicMock()
    trip.id = trip_id or uuid.uuid4()
    trip.user_id = user_id or uuid.uuid4()
    trip.status = status
    trip.origin_city = origin_city
    trip.destination_city = destination_city
    trip.departure_date = date.today() + timedelta(days=10)
    trip.return_date = None
    trip.num_days = 5
    trip.total_budget = Decimal("15000")
    trip.currency = "INR"
    trip.num_travelers = 2
    trip.transport_modes = ["train"]
    trip.dietary_prefs = []
    trip.interests = []
    trip.is_public = False
    trip.share_token = None
    trip.deleted_at = None
    trip.created_at = MagicMock()
    trip.updated_at = MagicMock()
    trip.raw_request = {}
    return trip


def make_create_request():
    """Build a minimal CreateTripRequest-like mock."""
    from schemas.api.trips import CreateTripRequest
    from schemas.enums import TransportMode, TravelerPace, AccommodationStyle
    from schemas.preferences import TravelerPreferences

    preferences = TravelerPreferences(
        transport_modes=[TransportMode.TRAIN],
        dietary=[],
        interests=[],
        pace=TravelerPace.MODERATE,
        accommodation_style=AccommodationStyle.MID_RANGE,
    )

    data = MagicMock()
    data.origin_city = "Mumbai"
    data.destination_city = "Goa"
    data.departure_date = date.today() + timedelta(days=10)
    data.return_date = None
    data.num_days = 5
    data.total_budget = Decimal("15000")
    data.currency = "INR"
    data.num_travelers = 2
    data.preferences = preferences
    data.model_dump = MagicMock(return_value={})
    return data


@pytest.fixture
def mock_db():
    db = AsyncMock()
    db.commit = AsyncMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    return db


@pytest.fixture
def trip_service(mock_db):
    return TripService(db=mock_db)


@pytest.fixture
def user():
    return make_user()


class TestCreateTrip:
    async def test_create_trip_returns_trip(self, trip_service, user, mock_db):
        created_trip = make_trip(user_id=user.id)
        data = make_create_request()

        with (
            patch.object(trip_service.trip_repo, "create", return_value=created_trip),
            patch.object(trip_service.pref_repo, "create", return_value=MagicMock()),
        ):
            result = await trip_service.create_trip(user_id=user.id, data=data)

        assert result.id == created_trip.id

    async def test_create_trip_sets_pending_status(self, trip_service, user, mock_db):
        created_trip = make_trip(user_id=user.id, status="pending")
        data = make_create_request()

        with (
            patch.object(trip_service.trip_repo, "create", return_value=created_trip),
            patch.object(trip_service.pref_repo, "create", return_value=MagicMock()),
        ):
            result = await trip_service.create_trip(user_id=user.id, data=data)

        assert result.status == "pending"

    async def test_create_trip_creates_preferences_atomically(
        self, trip_service, user, mock_db
    ):
        """Both trip and preferences must be created in the same service call."""
        created_trip = make_trip(user_id=user.id)
        pref_create = AsyncMock(return_value=MagicMock())
        data = make_create_request()

        with (
            patch.object(trip_service.trip_repo, "create", return_value=created_trip),
            patch.object(trip_service.pref_repo, "create", pref_create),
        ):
            await trip_service.create_trip(user_id=user.id, data=data)

        pref_create.assert_called_once()


class TestGetTrip:
    async def test_get_own_trip_returns_trip(self, trip_service, user):
        trip = make_trip(user_id=user.id)

        with patch.object(trip_service.trip_repo, "get_by_id", return_value=trip):
            result = await trip_service.get_trip(trip_id=trip.id, user_id=user.id)

        assert result.id == trip.id

    async def test_get_other_users_trip_raises_ownership_error(self, trip_service, user):
        other_user_id = uuid.uuid4()
        trip = make_trip(user_id=other_user_id)

        with patch.object(trip_service.trip_repo, "get_by_id", return_value=trip):
            with pytest.raises(TripOwnershipError):
                await trip_service.get_trip(trip_id=trip.id, user_id=user.id)

    async def test_get_nonexistent_trip_raises_not_found(self, trip_service, user):
        with patch.object(trip_service.trip_repo, "get_by_id", return_value=None):
            with pytest.raises(ResourceNotFoundError):
                await trip_service.get_trip(
                    trip_id=uuid.uuid4(), user_id=user.id
                )


class TestListTrips:
    async def test_list_returns_paginated_result(self, trip_service, user):
        trips = [make_trip(user_id=user.id) for _ in range(5)]

        with patch.object(
            trip_service.trip_repo, "list_for_user", return_value=(trips, 5)
        ):
            result_trips, total = await trip_service.list_trips(
                user_id=user.id,
                params=TripListParams(page=1, page_size=20),
            )

        assert len(result_trips) == 5
        assert total == 5

    async def test_list_empty_returns_zero_total(self, trip_service, user):
        with patch.object(
            trip_service.trip_repo, "list_for_user", return_value=([], 0)
        ):
            result_trips, total = await trip_service.list_trips(
                user_id=user.id,
                params=TripListParams(),
            )

        assert result_trips == []
        assert total == 0


class TestUpdateTrip:
    async def test_update_pending_trip_succeeds(self, trip_service, user, mock_db):
        trip = make_trip(user_id=user.id, status="pending")
        updated_trip = make_trip(user_id=user.id, status="pending")
        data = MagicMock()
        data.preferences = None
        data.origin_city = "Delhi"
        data.destination_city = None
        data.departure_date = None
        data.return_date = None
        data.num_days = None
        data.total_budget = None
        data.currency = None
        data.num_travelers = None

        with (
            patch.object(trip_service.trip_repo, "get_by_id", return_value=trip),
            patch.object(trip_service.trip_repo, "update", return_value=updated_trip),
        ):
            result = await trip_service.update_trip(
                trip_id=trip.id, user_id=user.id, data=data
            )

        assert result is not None

    async def test_update_non_pending_trip_raises(self, trip_service, user):
        trip = make_trip(user_id=user.id, status="completed")
        data = MagicMock()
        data.preferences = None

        with patch.object(trip_service.trip_repo, "get_by_id", return_value=trip):
            with pytest.raises(AuthorizationError):
                await trip_service.update_trip(
                    trip_id=trip.id, user_id=user.id, data=data
                )


class TestDeleteTrip:
    async def test_delete_own_trip_succeeds(self, trip_service, user, mock_db):
        trip = make_trip(user_id=user.id)
        soft_delete_mock = AsyncMock()

        with (
            patch.object(trip_service.trip_repo, "get_by_id", return_value=trip),
            patch.object(trip_service.trip_repo, "soft_delete", soft_delete_mock),
        ):
            await trip_service.delete_trip(trip_id=trip.id, user_id=user.id)

        soft_delete_mock.assert_called_once_with(trip)

    async def test_delete_other_users_trip_raises(self, trip_service, user):
        trip = make_trip(user_id=uuid.uuid4())

        with patch.object(trip_service.trip_repo, "get_by_id", return_value=trip):
            with pytest.raises(TripOwnershipError):
                await trip_service.delete_trip(trip_id=trip.id, user_id=user.id)

    async def test_delete_nonexistent_trip_raises(self, trip_service, user):
        with patch.object(trip_service.trip_repo, "get_by_id", return_value=None):
            with pytest.raises(ResourceNotFoundError):
                await trip_service.delete_trip(
                    trip_id=uuid.uuid4(), user_id=user.id
                )
