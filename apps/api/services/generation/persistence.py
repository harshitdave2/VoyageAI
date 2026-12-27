"""
ItineraryPersistenceService — Phase 8C.

Persists GeneratedItinerary domain objects to the database.

Responsibilities:
  1. Map GeneratedItinerary → Itinerary ORM record (including day_plans JSONB).
  2. Map GeneratedActivity → ItineraryItem ORM records.
  3. Update trip status: GENERATING → COMPLETED.
  4. Persist generation metadata (Architecture Change #4).
  5. Transaction safety: the caller provides the session and controls commit.
  6. On failure: mark_failed() sets trip → FAILED with failure_reason.

This service never commits or rolls back — the orchestrator / router
owns the transaction boundary.
"""

from __future__ import annotations

from datetime import datetime, time as time_type, timezone
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from models import Itinerary, ItineraryItem, Trip
from repositories.itinerary_repository import ItineraryRepository
from services.ai.itinerary.domain import GeneratedDay, GeneratedItinerary

logger = structlog.get_logger(__name__)


class ItineraryPersistenceService:
    """
    Persists AI-generated itineraries to the database.

    Usage::

        service = ItineraryPersistenceService()
        itinerary_orm, items = await service.persist(
            trip=trip,
            itinerary=generated_itinerary,
            generation_meta=meta_dict,
            db=session,
        )
    """

    async def persist(
        self,
        *,
        trip: Trip,
        itinerary: GeneratedItinerary,
        generation_meta: dict[str, Any],
        db: AsyncSession,
    ) -> tuple[Itinerary, list[ItineraryItem]]:
        """
        Persist a GeneratedItinerary and its items, then update trip status.

        This method does NOT commit — the caller controls the transaction.

        Steps:
          1. Serialize GeneratedItinerary.days → JSONB (day_plans).
          2. Create Itinerary ORM record.
          3. Create ItineraryItem records for every activity.
          4. Update trip status → COMPLETED.

        Args:
            trip: The Trip ORM object (must be in GENERATING status).
            itinerary: The completed GeneratedItinerary domain object.
            generation_meta: Generation metadata dict (Architecture Change #4).
            db: AsyncSession for all database operations.

        Returns:
            Tuple of (Itinerary ORM, list of ItineraryItem ORM).

        Raises:
            Any SQLAlchemy exception — the caller handles rollback.
        """
        repo = ItineraryRepository(db)

        log = logger.bind(
            trip_id=str(trip.id),
            itinerary_id=str(itinerary.itinerary_id),
            num_days=itinerary.num_days,
        )
        log.info("persistence_started")

        # 1. Serialize day_plans to JSONB
        day_plans_json = self._serialize_day_plans(itinerary)

        # 2. Create Itinerary record (reusing canonical domain itinerary_id as DB PK)
        itinerary_orm = await repo.create_itinerary(
            id=itinerary.itinerary_id,
            trip_id=trip.id,
            day_plans=day_plans_json,
            ai_explanation=itinerary.planning_notes,
            total_cost_estimate=itinerary.grand_total_cost,
            transport_cost=itinerary.total_cost_transport,
            accommodation_cost=itinerary.total_cost_hotel,
            food_cost=itinerary.total_cost_food,
            activities_cost=itinerary.total_cost_activities,
            misc_cost=itinerary.total_cost_misc,
            generation_meta=generation_meta,
        )

        # 3. Create ItineraryItem records
        item_dicts = self._build_item_dicts(itinerary)
        items = await repo.create_items(
            itinerary_id=itinerary_orm.id,
            trip_id=trip.id,
            items=item_dicts,
        )

        # 4. Update trip status → COMPLETED
        await repo.set_trip_completed(trip)

        log.info(
            "persistence_completed",
            itinerary_db_id=str(itinerary_orm.id),
            items_created=len(items),
        )
        return itinerary_orm, items

    async def mark_failed(
        self,
        *,
        trip: Trip,
        reason: str,
        db: AsyncSession,
    ) -> None:
        """
        Mark a trip as FAILED with a failure reason.

        Does NOT commit — the caller controls the transaction.
        """
        repo = ItineraryRepository(db)
        await repo.set_trip_failed(trip, reason)
        logger.warning(
            "persistence_mark_failed",
            trip_id=str(trip.id),
            reason=reason,
        )

    # ------------------------------------------------------------------
    # Serialization helpers
    # ------------------------------------------------------------------

    def _serialize_day_plans(
        self, itinerary: GeneratedItinerary
    ) -> list[dict[str, Any]]:
        """
        Convert GeneratedItinerary.days → list[dict] for JSONB storage.

        Each day is serialized with its activities, costs, and metadata.
        """
        result: list[dict[str, Any]] = []
        for day in itinerary.days:
            day_dict: dict[str, Any] = {
                "day_number": day.day_number,
                "date": str(day.date),
                "title": day.title,
                "theme": day.theme,
                "intensity": day.intensity,
                "hotel_name": day.hotel_name,
                "hotel_zone": day.hotel_zone,
                "meals_summary": day.meals_summary,
                "daily_cost_activities": str(day.daily_cost_activities),
                "daily_cost_hotel": str(day.daily_cost_hotel),
                "daily_cost_food": str(day.daily_cost_food),
                "daily_cost_total": str(day.daily_cost_total),
                "ai_notes": day.ai_notes,
                "activities": [
                    {
                        "cost": str(act.cost),
                        "sequence": act.sequence,
                        "time": act.time,
                        "activity_type": act.activity_type.value,
                        "title": act.title,
                        "description": act.description,
                        "duration_minutes": act.duration_minutes,
                        "location_name": act.location_name,
                        "catalogue_ref": act.catalogue_ref,
                    }
                    for act in day.activities
                ],
            }
            result.append(day_dict)
        return result

    def _build_item_dicts(
        self, itinerary: GeneratedItinerary
    ) -> list[dict[str, Any]]:
        """
        Flatten all GeneratedDay.activities → list[dict] for ItineraryItem creation.
        """
        items: list[dict[str, Any]] = []
        for day in itinerary.days:
            for act in day.activities:
                # Parse HH:MM string to time object
                start_time = None
                if act.time:
                    try:
                        parts = act.time.split(":")
                        start_time = time_type(int(parts[0]), int(parts[1]))
                    except (ValueError, IndexError):
                        start_time = None

                items.append({
                    "day_number": day.day_number,
                    "item_order": act.sequence,
                    "item_type": act.activity_type.value,
                    "title": act.title,
                    "description": act.description,
                    "location_name": act.location_name,
                    "start_time": start_time,
                    "duration_minutes": act.duration_minutes,
                    "estimated_cost": act.cost,
                    "item_date": day.date,
                    "ai_notes": None,
                    "attributes": {
                        "catalogue_ref": act.catalogue_ref,
                    } if act.catalogue_ref else {},
                })
        return items
