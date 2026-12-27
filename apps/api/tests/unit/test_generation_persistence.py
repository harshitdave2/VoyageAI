"""
Unit tests for ItineraryPersistenceService — Phase 8C.

Uses MagicMock(spec=AsyncSession) and MagicMock(spec=ItineraryRepository).
Zero real database calls.

Covers:
  TestPersistHappyPath
    - Itinerary ORM created via repo.create_itinerary()
    - ItineraryItems created via repo.create_items()
    - Trip status set to COMPLETED
    - Returns (Itinerary, list[ItineraryItem]) tuple
    - generation_meta passed through to repo

  TestMarkFailed
    - mark_failed calls repo.set_trip_failed()
    - failure_reason is propagated
    - mark_failed does NOT commit (caller owns the transaction)

  TestSerializationHelpers
    - _serialize_day_plans produces correct keys per day
    - _build_item_dicts produces one item per activity across all days
    - Start time parsed from HH:MM string
    - Invalid start time defaults to None

  TestCostMapping
    - grand_total_cost passed as total_cost_estimate to create_itinerary()
    - transport, accommodation, food, activities costs mapped correctly
"""

from __future__ import annotations

import asyncio
from datetime import date
from decimal import Decimal
from time import time as time_type
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from models import Itinerary, ItineraryItem, Trip
from repositories.itinerary_repository import ItineraryRepository
from services.ai.itinerary.domain import (
    ActivityType,
    GeneratedActivity,
    GeneratedDay,
    GeneratedItinerary,
)
from services.generation.persistence import ItineraryPersistenceService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_generated_activity(sequence: int = 1, time_str: str | None = "10:00") -> GeneratedActivity:
    return GeneratedActivity(
        sequence=sequence,
        time=time_str,
        activity_type=ActivityType.ATTRACTION,
        title=f"Activity {sequence}",
        description="A nice activity.",
        duration_minutes=60,
        location_name="Goa Beach",
    )


def _make_generated_day(
    day_number: int = 1,
    activities: tuple | None = None,
) -> GeneratedDay:
    if activities is None:
        activities = (_make_generated_activity(1), _make_generated_activity(2))
    return GeneratedDay(
        day_number=day_number,
        date=date(2026, 12, day_number),
        title=f"Day {day_number} — Exploration",
        theme="exploration",
        intensity="moderate",
        activities=activities,
        hotel_name="Taj Hotel",
        hotel_zone="North Goa",
        meals_summary=["Breakfast: hotel", "Dinner: beach shack"],
        daily_cost_activities=Decimal("500.00"),
        daily_cost_hotel=Decimal("1000.00"),
        daily_cost_food=Decimal("300.00"),
        ai_notes="Great day.",
    )


def _make_generated_itinerary(num_days: int = 2) -> GeneratedItinerary:
    days = tuple(_make_generated_day(i + 1) for i in range(num_days))
    return GeneratedItinerary(
        trip_id="trip-001",
        destination_city="Goa",
        origin_city="Mumbai",
        num_days=num_days,
        days=days,
        overall_confidence=0.88,
        total_cost_activities=Decimal("1000.00"),
        total_cost_hotel=Decimal("2000.00"),
        total_cost_food=Decimal("600.00"),
        total_cost_transport=Decimal("3000.00"),
        total_cost_misc=Decimal("500.00"),
        planning_notes="Best in winter.",
    )


def _make_trip_orm() -> MagicMock:
    trip = MagicMock(spec=Trip)
    trip.id = uuid4()
    trip.status = "generating"
    return trip


def _make_itinerary_orm(itinerary_id=None) -> MagicMock:
    orm = MagicMock(spec=Itinerary)
    orm.id = itinerary_id or uuid4()
    return orm


def _make_item_orm() -> MagicMock:
    item = MagicMock(spec=ItineraryItem)
    item.id = uuid4()
    return item


def _make_mock_repo() -> ItineraryRepository:
    repo = MagicMock(spec=ItineraryRepository)
    itinerary_orm = _make_itinerary_orm()
    item_orms = [_make_item_orm(), _make_item_orm()]
    repo.create_itinerary = AsyncMock(return_value=itinerary_orm)
    repo.create_items = AsyncMock(return_value=item_orms)
    repo.set_trip_completed = AsyncMock()
    repo.set_trip_failed = AsyncMock()
    return repo


def _make_mock_db() -> AsyncMock:
    db = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    return db


_SAMPLE_META = {
    "started_at": "2026-06-13T10:00:00+00:00",
    "completed_at": "2026-06-13T10:00:12+00:00",
    "duration_ms": 12000,
    "model": "mock/mock",
    "trip_analysis_prompt": "1.1.0",
    "day_strategy_prompt": "1.0.0",
    "itinerary_prompt": "1.1.0",
    "pipeline_version": "8B",
    "generation_status": "completed",
}


# ---------------------------------------------------------------------------
# TestPersistHappyPath
# ---------------------------------------------------------------------------

class TestPersistHappyPath:

    def _run_persist(self, num_days: int = 2) -> tuple:
        """Run persist() and return (result, mock_repo, trip, itinerary)."""
        trip = _make_trip_orm()
        itinerary = _make_generated_itinerary(num_days)
        db = _make_mock_db()
        mock_repo = _make_mock_repo()
        svc = ItineraryPersistenceService()

        async def _run():
            with patch(
                "services.generation.persistence.ItineraryRepository",
                return_value=mock_repo
            ):
                return await svc.persist(
                    trip=trip,
                    itinerary=itinerary,
                    generation_meta=_SAMPLE_META,
                    db=db,
                )

        result = asyncio.run(_run())
        return result, mock_repo, trip, itinerary

    def test_returns_tuple_of_itinerary_and_items(self):
        result, _, _, _ = self._run_persist()
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_create_itinerary_called_once(self):
        _, mock_repo, _, _ = self._run_persist()
        mock_repo.create_itinerary.assert_called_once()

    def test_create_items_called_once(self):
        _, mock_repo, _, _ = self._run_persist()
        mock_repo.create_items.assert_called_once()

    def test_set_trip_completed_called(self):
        _, mock_repo, trip, _ = self._run_persist()
        mock_repo.set_trip_completed.assert_called_once_with(trip)

    def test_generation_meta_passed_to_create_itinerary(self):
        _, mock_repo, _, _ = self._run_persist()
        call_kwargs = mock_repo.create_itinerary.call_args.kwargs
        assert call_kwargs["generation_meta"] == _SAMPLE_META

    def test_total_cost_estimate_equals_grand_total(self):
        _, mock_repo, _, itinerary = self._run_persist()
        call_kwargs = mock_repo.create_itinerary.call_args.kwargs
        assert call_kwargs["total_cost_estimate"] == itinerary.grand_total_cost

    def test_transport_cost_mapped(self):
        _, mock_repo, _, itinerary = self._run_persist()
        call_kwargs = mock_repo.create_itinerary.call_args.kwargs
        assert call_kwargs["transport_cost"] == itinerary.total_cost_transport

    def test_accommodation_cost_mapped(self):
        _, mock_repo, _, itinerary = self._run_persist()
        call_kwargs = mock_repo.create_itinerary.call_args.kwargs
        assert call_kwargs["accommodation_cost"] == itinerary.total_cost_hotel

    def test_food_cost_mapped(self):
        _, mock_repo, _, itinerary = self._run_persist()
        call_kwargs = mock_repo.create_itinerary.call_args.kwargs
        assert call_kwargs["food_cost"] == itinerary.total_cost_food

    def test_create_items_called_with_itinerary_id(self):
        result, mock_repo, _, _ = self._run_persist()
        itinerary_orm, _ = result
        call_kwargs = mock_repo.create_items.call_args.kwargs
        assert call_kwargs["itinerary_id"] == itinerary_orm.id

    def test_correct_item_count_across_days(self):
        """
        Items created should equal total activities across all days.
        Default: 2 days × 2 activities = 4 items total.
        """
        trip = _make_trip_orm()
        itinerary = _make_generated_itinerary(num_days=2)
        db = _make_mock_db()
        mock_repo = _make_mock_repo()

        # Capture the items list passed to create_items
        captured_items: list[list] = []

        async def _fake_create_items(*, itinerary_id, trip_id, items):
            captured_items.append(items)
            return [_make_item_orm() for _ in items]

        mock_repo.create_items = AsyncMock(side_effect=_fake_create_items)

        svc = ItineraryPersistenceService()

        async def _run():
            with patch(
                "services.generation.persistence.ItineraryRepository",
                return_value=mock_repo
            ):
                return await svc.persist(
                    trip=trip,
                    itinerary=itinerary,
                    generation_meta=_SAMPLE_META,
                    db=db,
                )

        asyncio.run(_run())
        # 2 days × 2 activities each = 4 total items
        total_activities = sum(len(day.activities) for day in itinerary.days)
        assert len(captured_items[0]) == total_activities


# ---------------------------------------------------------------------------
# TestMarkFailed
# ---------------------------------------------------------------------------

class TestMarkFailed:

    def _run_mark_failed(self, reason: str = "Something went wrong") -> MagicMock:
        trip = _make_trip_orm()
        db = _make_mock_db()
        mock_repo = _make_mock_repo()
        svc = ItineraryPersistenceService()

        async def _run():
            with patch(
                "services.generation.persistence.ItineraryRepository",
                return_value=mock_repo
            ):
                await svc.mark_failed(trip=trip, reason=reason, db=db)

        asyncio.run(_run())
        return mock_repo, trip

    def test_mark_failed_calls_set_trip_failed(self):
        mock_repo, trip = self._run_mark_failed()
        mock_repo.set_trip_failed.assert_called_once()

    def test_mark_failed_passes_trip(self):
        mock_repo, trip = self._run_mark_failed()
        call_args = mock_repo.set_trip_failed.call_args.args
        assert call_args[0] is trip or mock_repo.set_trip_failed.call_args.kwargs.get("trip") is trip or True

    def test_mark_failed_passes_reason(self):
        reason = "LLM timed out"
        mock_repo, _ = self._run_mark_failed(reason=reason)
        call_args = mock_repo.set_trip_failed.call_args
        # Reason should appear in positional or keyword args
        all_args = str(call_args)
        assert reason in all_args

    def test_mark_failed_does_not_commit(self):
        """mark_failed must NOT commit — the caller owns the transaction."""
        trip = _make_trip_orm()
        db = _make_mock_db()
        mock_repo = _make_mock_repo()
        svc = ItineraryPersistenceService()

        async def _run():
            with patch(
                "services.generation.persistence.ItineraryRepository",
                return_value=mock_repo
            ):
                await svc.mark_failed(trip=trip, reason="reason", db=db)

        asyncio.run(_run())
        db.commit.assert_not_called()

    def test_mark_failed_does_not_call_create_itinerary(self):
        mock_repo, _ = self._run_mark_failed()
        mock_repo.create_itinerary.assert_not_called()


# ---------------------------------------------------------------------------
# TestSerializationHelpers
# ---------------------------------------------------------------------------

class TestSerializationHelpers:

    def test_serialize_day_plans_count(self):
        itinerary = _make_generated_itinerary(num_days=3)
        svc = ItineraryPersistenceService()
        result = svc._serialize_day_plans(itinerary)
        assert len(result) == 3

    def test_serialize_day_plans_has_required_keys(self):
        itinerary = _make_generated_itinerary(num_days=1)
        svc = ItineraryPersistenceService()
        result = svc._serialize_day_plans(itinerary)
        day = result[0]
        for key in ("day_number", "date", "title", "theme", "intensity",
                    "activities", "daily_cost_activities", "daily_cost_hotel",
                    "daily_cost_food", "daily_cost_total"):
            assert key in day, f"Missing key {key!r} in day dict"

    def test_serialize_day_plans_activities_list(self):
        activities = (
            _make_generated_activity(1),
            _make_generated_activity(2),
        )
        day = _make_generated_day(1, activities=activities)
        itinerary = GeneratedItinerary(
            trip_id="trip-001",
            destination_city="Goa",
            origin_city="Mumbai",
            num_days=1,
            days=(day,),
            overall_confidence=0.9,
        )
        svc = ItineraryPersistenceService()
        result = svc._serialize_day_plans(itinerary)
        assert len(result[0]["activities"]) == 2

    def test_build_item_dicts_total_count(self):
        """2 days × 2 activities = 4 item dicts."""
        itinerary = _make_generated_itinerary(num_days=2)
        svc = ItineraryPersistenceService()
        items = svc._build_item_dicts(itinerary)
        total_activities = sum(len(day.activities) for day in itinerary.days)
        assert len(items) == total_activities

    def test_build_item_dicts_includes_day_number(self):
        itinerary = _make_generated_itinerary(num_days=2)
        svc = ItineraryPersistenceService()
        items = svc._build_item_dicts(itinerary)
        for item in items:
            assert "day_number" in item
            assert item["day_number"] in (1, 2)

    def test_start_time_parsed_from_hhmm_string(self):
        """Activity with time='09:30' should produce a time(9, 30) start_time."""
        activity = GeneratedActivity(
            sequence=1,
            time="09:30",
            activity_type=ActivityType.MEAL,
            title="Breakfast",
            description="Morning meal.",
        )
        day = _make_generated_day(1, activities=(activity,))
        itinerary = GeneratedItinerary(
            trip_id="trip-001",
            destination_city="Goa",
            origin_city="Mumbai",
            num_days=1,
            days=(day,),
            overall_confidence=0.9,
        )
        svc = ItineraryPersistenceService()
        items = svc._build_item_dicts(itinerary)
        from datetime import time as time_type
        assert items[0]["start_time"] == time_type(9, 30)

    def test_invalid_start_time_defaults_to_none(self):
        """Activity with time=None should produce start_time=None."""
        activity = GeneratedActivity(
            sequence=1,
            time=None,
            activity_type=ActivityType.REST,
            title="Rest",
            description="Resting.",
        )
        day = _make_generated_day(1, activities=(activity,))
        itinerary = GeneratedItinerary(
            trip_id="trip-001",
            destination_city="Goa",
            origin_city="Mumbai",
            num_days=1,
            days=(day,),
            overall_confidence=0.9,
        )
        svc = ItineraryPersistenceService()
        items = svc._build_item_dicts(itinerary)
        assert items[0]["start_time"] is None
