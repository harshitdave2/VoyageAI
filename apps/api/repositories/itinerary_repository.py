"""
ItineraryRepository — data access for itineraries + itinerary_items tables.

Phase 8C persistence layer.

Key behaviors:
  - create_itinerary + create_items are called in the same transaction.
  - No commit here — the caller (PersistenceService) controls the transaction.
  - lock_trip_for_generation uses SELECT ... FOR UPDATE to prevent
    concurrent generation of the same trip (Architecture Change #3).

Design mirrors TripRepository / TripPreferenceRepository.
"""

from datetime import datetime, time as time_type, timezone
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

import structlog
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models import Itinerary, ItineraryItem, Trip
from schemas.enums import TripStatus

logger = structlog.get_logger(__name__)


class ItineraryRepository:
    """Repository for Itinerary and ItineraryItem entity operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # Trip locking (Architecture Change #3 — concurrency protection)
    # ------------------------------------------------------------------

    async def lock_trip_for_generation(
        self,
        trip_id: UUID,
        user_id: UUID,
    ) -> Optional[Trip]:
        """
        Load and lock a trip row with SELECT ... FOR UPDATE.

        This prevents two concurrent generation requests from both
        reading PENDING status and starting generation.

        The lock is held until the transaction is committed or rolled back.

        Returns:
            The Trip ORM object (locked), or None if the trip does not exist,
            is soft-deleted, or belongs to a different user.
        """
        result = await self.db.execute(
            select(Trip)
            .where(
                Trip.id == trip_id,
                Trip.user_id == user_id,
                Trip.deleted_at.is_(None),
            )
            .with_for_update()
        )
        return result.scalar_one_or_none()

    # ------------------------------------------------------------------
    # Trip status transitions
    # ------------------------------------------------------------------

    async def set_trip_generating(self, trip: Trip) -> Trip:
        """
        Transition trip status: PENDING → GENERATING.

        Sets generation_started_at to the current UTC time.
        Does NOT commit — caller must commit.
        """
        trip.status = TripStatus.GENERATING.value
        trip.generation_started_at = datetime.now(tz=timezone.utc)
        await self.db.flush()
        logger.info(
            "trip_status_generating",
            trip_id=str(trip.id),
        )
        return trip

    async def set_trip_completed(self, trip: Trip) -> Trip:
        """
        Transition trip status: GENERATING → COMPLETED.

        Sets generation_completed_at to the current UTC time.
        """
        trip.status = TripStatus.COMPLETED.value
        trip.generation_completed_at = datetime.now(tz=timezone.utc)
        await self.db.flush()
        logger.info(
            "trip_status_completed",
            trip_id=str(trip.id),
        )
        return trip

    async def set_trip_failed(
        self, trip: Trip, reason: str
    ) -> Trip:
        """
        Transition trip status: any → FAILED.

        Sets failure_reason for debugging.
        """
        trip.status = TripStatus.FAILED.value
        trip.failure_reason = reason
        await self.db.flush()
        logger.warning(
            "trip_status_failed",
            trip_id=str(trip.id),
            reason=reason,
        )
        return trip

    # ------------------------------------------------------------------
    # Itinerary CRUD
    # ------------------------------------------------------------------

    async def create_itinerary(
        self,
        *,
        id: Optional[UUID] = None,
        trip_id: UUID,
        day_plans: list[dict[str, Any]],
        ai_explanation: Optional[str],
        total_cost_estimate: Decimal,
        transport_cost: Decimal,
        accommodation_cost: Decimal,
        food_cost: Decimal,
        activities_cost: Decimal,
        misc_cost: Decimal,
        generation_meta: dict[str, Any],
    ) -> Itinerary:
        """
        Create an Itinerary record.

        If `id` is provided (e.g. from GeneratedItinerary.itinerary_id), it is
        used as the database primary key, ensuring a single canonical UUID is used
        across domain models, audit logs, database records, and SSE events.

        Does NOT commit — caller controls the transaction.
        """
        kwargs: dict[str, Any] = dict(
            trip_id=trip_id,
            day_plans=day_plans,
            ai_explanation=ai_explanation,
            ai_tips=[],
            generation_meta=generation_meta,
            total_cost_estimate=total_cost_estimate,
            transport_cost=transport_cost,
            accommodation_cost=accommodation_cost,
            food_cost=food_cost,
            activities_cost=activities_cost,
            misc_cost=misc_cost,
            version=1,
        )
        if id is not None:
            kwargs["id"] = id

        itinerary = Itinerary(**kwargs)
        self.db.add(itinerary)
        await self.db.flush()
        logger.info(
            "itinerary_created",
            itinerary_id=str(itinerary.id),
            trip_id=str(trip_id),
        )
        return itinerary

    async def create_items(
        self,
        *,
        itinerary_id: UUID,
        trip_id: UUID,
        items: list[dict[str, Any]],
    ) -> list[ItineraryItem]:
        """
        Bulk-create ItineraryItem records.

        Each item dict must contain: day_number, item_order, item_type,
        title, and optionally: description, location_name, start_time,
        duration_minutes, estimated_cost, item_date, ai_notes, attributes.

        Does NOT commit — caller controls the transaction.
        """
        created: list[ItineraryItem] = []
        for item_data in items:
            item = ItineraryItem(
                itinerary_id=itinerary_id,
                trip_id=trip_id,
                day_number=item_data["day_number"],
                item_order=item_data["item_order"],
                item_type=item_data["item_type"],
                title=item_data["title"],
                description=item_data.get("description"),
                location_name=item_data.get("location_name"),
                start_time=item_data.get("start_time"),
                duration_minutes=item_data.get("duration_minutes"),
                estimated_cost=item_data.get("estimated_cost", Decimal("0")),
                item_date=item_data.get("item_date"),
                ai_notes=item_data.get("ai_notes"),
                attributes=item_data.get("attributes", {}),
            )
            self.db.add(item)
            created.append(item)
        await self.db.flush()
        logger.info(
            "itinerary_items_created",
            itinerary_id=str(itinerary_id),
            count=len(created),
        )
        return created

    async def get_by_id(self, itinerary_id: UUID) -> Optional[Itinerary]:
        """Fetch an itinerary by its primary key ID."""
        result = await self.db.execute(
            select(Itinerary).where(Itinerary.id == itinerary_id)
        )
        return result.scalar_one_or_none()

    async def get_by_trip_id(self, trip_id: UUID) -> Optional[Itinerary]:
        """Fetch the itinerary for a given trip."""
        result = await self.db.execute(
            select(Itinerary).where(Itinerary.trip_id == trip_id).order_by(Itinerary.version.desc(), Itinerary.created_at.desc()).limit(1)
        )
        return result.scalar_one_or_none()
