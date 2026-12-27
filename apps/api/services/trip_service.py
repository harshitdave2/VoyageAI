"""
TripService — trip lifecycle management.

Responsibilities:
  - Create trip + preferences atomically (same transaction)
  - Enforce user ownership on all read/write/delete operations
  - Apply soft deletes
  - Paginate and filter trip lists

Invariants enforced:
  - A user can only access their own trips.
  - Only PENDING trips can be updated or deleted.
  - Trip creation sets status = PENDING; no itinerary is generated here.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional
from uuid import UUID

import structlog
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from api.exceptions import (
    AuthorizationError,
    ResourceNotFoundError,
    TripOwnershipError,
)
from models import Trip
from repositories.trip_preference_repository import TripPreferenceRepository
from repositories.trip_repository import TripRepository
from schemas.api.trips import CreateTripRequest, UpdateTripRequest
from schemas.enums import TripStatus

logger = structlog.get_logger(__name__)


@dataclass
class TripListParams:
    """Validated parameters for trip list queries."""

    page: int = 1
    page_size: int = 20
    status: Optional[str] = None
    sort_by: str = "created_at"
    sort_desc: bool = True


class TripService:
    """Business logic for trip CRUD and ownership enforcement."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.trip_repo = TripRepository(db)
        self.pref_repo = TripPreferenceRepository(db)

    async def create_trip(
        self, user_id: UUID, data: CreateTripRequest
    ) -> Trip:
        """
        Create a new trip and its associated preferences atomically.

        Both the Trip and TripPreferences records are created in a single
        transaction. If either fails, both are rolled back.

        Args:
            user_id: The authenticated user's UUID.
            data:    Validated CreateTripRequest.

        Returns:
            The newly created Trip ORM object.
        """
        prefs = data.preferences

        # Snapshot preferences as simple string lists for the trips table
        transport_modes = [str(m) for m in prefs.transport_modes]
        dietary_prefs = [str(d) for d in prefs.dietary]
        interests = [str(i) for i in prefs.interests]

        # Create the trip record
        trip = await self.trip_repo.create(
            user_id=user_id,
            origin_city=data.origin_city,
            origin_city_code=None,
            destination_city=data.destination_city,
            destination_city_code=None,
            departure_date=data.departure_date,
            return_date=data.return_date,
            num_days=data.num_days,
            total_budget=data.total_budget,
            currency=data.currency,
            transport_modes=transport_modes,
            dietary_prefs=dietary_prefs,
            interests=interests,
            num_travelers=data.num_travelers,
            raw_request=data.model_dump(mode="json"),
        )

        # Create the detailed preferences record in the same transaction
        await self.pref_repo.create(
            trip_id=trip.id,
            accommodation_style=prefs.model_dump(mode="json")["accommodation_style"] if prefs.accommodation_style else None,
            dietary_restrictions=dietary_prefs,
            cuisine_preferences=[],
            preferred_pace=prefs.model_dump(mode="json")["pace"] if prefs.pace else None,
            preferred_seat_class=prefs.model_dump(mode="json")["preferred_seat_class"] if prefs.preferred_seat_class else None,
            mobility_requirements=[prefs.mobility_notes] if prefs.mobility_notes else [],
            prefer_vegetarian_restaurants=prefs.is_vegetarian_only,
        )

        await self.db.commit()
        await self.db.refresh(trip)

        logger.info(
            "trip_created_service",
            trip_id=str(trip.id),
            user_id=str(user_id),
        )
        return trip

    async def get_trip(self, trip_id: UUID, user_id: UUID) -> Trip:
        """
        Retrieve a trip, verifying the caller owns it.

        Args:
            trip_id: UUID of the trip to retrieve.
            user_id: The authenticated user's UUID.

        Returns:
            The Trip ORM object.

        Raises:
            ResourceNotFoundError: If the trip does not exist.
            TripOwnershipError:    If the trip belongs to another user.
        """
        trip = await self.trip_repo.get_by_id(trip_id)
        if not trip:
            raise ResourceNotFoundError(f"Trip {trip_id} not found.")
        if trip.user_id != user_id:
            raise TripOwnershipError()
        return trip

    async def list_trips(
        self, user_id: UUID, params: TripListParams
    ) -> tuple[list[Trip], int]:
        """
        Paginated list of trips for the authenticated user.

        Args:
            user_id: The authenticated user's UUID.
            params:  Pagination and filter parameters.

        Returns:
            Tuple of (list of Trip objects, total count).
        """
        return await self.trip_repo.list_for_user(
            user_id=user_id,
            page=params.page,
            page_size=params.page_size,
            status_filter=params.status,
            sort_by=params.sort_by,
            sort_desc=params.sort_desc,
        )

    async def update_trip(
        self, trip_id: UUID, user_id: UUID, data: UpdateTripRequest
    ) -> Trip:
        """
        Update a PENDING trip's fields.

        Only trips in PENDING status may be updated. Once a trip is
        GENERATING or COMPLETED, edits would require replanning (Phase 4+).

        Args:
            trip_id: UUID of the trip to update.
            user_id: The authenticated user's UUID.
            data:    Validated UpdateTripRequest.

        Returns:
            The updated Trip ORM object.

        Raises:
            ResourceNotFoundError: If the trip does not exist.
            TripOwnershipError:    If the trip belongs to another user.
            AuthorizationError:    If the trip is not in PENDING status.
        """
        trip = await self.get_trip(trip_id, user_id)

        if trip.status != TripStatus.PENDING.value:
            raise AuthorizationError(
                f"Only PENDING trips can be updated. "
                f"Current status: {trip.status}."
            )

        # Build update dict from provided fields only
        update_fields = {}
        simple_fields = [
            "origin_city", "destination_city", "departure_date",
            "return_date", "num_days", "total_budget", "currency",
            "num_travelers",
        ]
        for field in simple_fields:
            value = getattr(data, field, None)
            if value is not None:
                update_fields[field] = value

        if isinstance(trip.raw_request, dict):
            merged = {**trip.raw_request, **data.model_dump(mode="json", exclude_none=True)}
            if {"additional_destinations", "stop_days", "preferred_departure"}.intersection(merged):
                if data.stop_days is None and data.additional_destinations is not None:
                    merged["stop_days"] = []
                try:
                    checked = CreateTripRequest.model_validate(merged)
                except ValidationError as exc:
                    raise HTTPException(422, exc.errors()[0]["msg"]) from exc
                merged = checked.model_dump(mode="json")
                update_fields.update(origin_city=checked.origin_city, destination_city=checked.destination_city,
                                     num_days=checked.num_days)
            update_fields["raw_request"] = merged
        if update_fields:
            trip = await self.trip_repo.update(trip, **update_fields)

        # Update preferences if provided
        if data.preferences:
            prefs_record = await self.pref_repo.get_by_trip_id(trip_id)
            if prefs_record:
                pref_update = {
                    "dietary_restrictions": [str(d) for d in data.preferences.dietary],
                    "preferred_pace": data.preferences.model_dump(mode="json")["pace"],
                    "accommodation_style": data.preferences.model_dump(mode="json")["accommodation_style"],
                }
                await self.pref_repo.update(prefs_record, **pref_update)

                # Also update the snapshot on the trip record
                trip = await self.trip_repo.update(
                    trip,
                    transport_modes=[str(m) for m in data.preferences.transport_modes],
                    dietary_prefs=[str(d) for d in data.preferences.dietary],
                    interests=[str(i) for i in data.preferences.interests],
                )

        await self.db.commit()
        await self.db.refresh(trip)
        return trip

    async def delete_trip(self, trip_id: UUID, user_id: UUID) -> None:
        """
        Soft-delete a trip.

        Args:
            trip_id: UUID of the trip to delete.
            user_id: The authenticated user's UUID.

        Raises:
            ResourceNotFoundError: If the trip does not exist.
            TripOwnershipError:    If the trip belongs to another user.
        """
        trip = await self.get_trip(trip_id, user_id)
        await self.trip_repo.soft_delete(trip)
        await self.db.commit()
        logger.info("trip_deleted", trip_id=str(trip_id), user_id=str(user_id))
