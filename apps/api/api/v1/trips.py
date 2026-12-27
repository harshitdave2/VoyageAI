"""
Trip CRUD routes — POST/GET/PUT/DELETE /trips

All endpoints require authentication.
User ownership is enforced by TripService — no trip belonging to
another user is ever returned to the caller.

Pagination:
  GET /trips accepts ?page=1&page_size=20&status=pending&sort_by=created_at&sort_desc=true
"""

import math
from typing import Optional
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies import get_db, get_current_user
from models import Trip, User
from repositories.itinerary_repository import ItineraryRepository
from schemas.api.common import PaginatedResponse, PaginationMeta
from schemas.api.trips import (
    CreateTripRequest,
    CreateTripResponse,
    TripDetailResponse,
    UpdateTripRequest,
)
from schemas.enums import TripStatus
from schemas.preferences import TravelerPreferences
from schemas.trip import TripSummary, TripResponse
from services.route_plan import route_plan, snapshot
from services.trip_service import TripListParams, TripService

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["Trips"])


def _to_trip_summary(trip: Trip) -> TripSummary:
    """Convert Trip ORM object to TripSummary schema."""
    return TripSummary(
        id=trip.id,
        origin_city=trip.origin_city,
        destination_city=trip.destination_city,
        additional_destinations=snapshot(trip).get("additional_destinations", []),
        departure_date=trip.departure_date,
        num_days=trip.num_days,
        total_budget=trip.total_budget,
        currency=trip.currency,
        num_travelers=trip.num_travelers,
        status=TripStatus(trip.status),
        share_token=trip.share_token,
        created_at=trip.created_at,
    )


def _to_trip_response(trip: Trip) -> TripDetailResponse:
    """Convert Trip ORM object to full TripDetailResponse schema."""
    # Build a minimal TravelerPreferences from the snapshot
    from schemas.enums import TransportMode, TravelerPace, AccommodationStyle

    transport_modes = [
        TransportMode(m) for m in (trip.transport_modes or [])
        if m in TransportMode._value2member_map_
    ]
    if not transport_modes:
        transport_modes = [TransportMode.TRAIN]

    preferences = TravelerPreferences(
        transport_modes=transport_modes,
        dietary=[],
        interests=[],
        pace=TravelerPace.MODERATE,
        accommodation_style=AccommodationStyle.MID_RANGE,
    )

    if isinstance(trip.raw_request, dict) and trip.raw_request.get("preferences"):
        preferences = TravelerPreferences.model_validate(trip.raw_request["preferences"])

    return TripDetailResponse(
        id=trip.id,
        origin_city=trip.origin_city,
        destination_city=trip.destination_city,
        additional_destinations=snapshot(trip).get("additional_destinations", []),
        departure_date=trip.departure_date,
        return_date=trip.return_date,
        num_days=trip.num_days,
        total_budget=trip.total_budget,
        currency=trip.currency,
        num_travelers=trip.num_travelers,
        status=TripStatus(trip.status),
        share_token=trip.share_token,
        created_at=trip.created_at,
        preferences=preferences,
        stop_days=snapshot(trip).get("stop_days", []),
        preferred_departure=snapshot(trip).get("preferred_departure", "08:00"),
        legs=route_plan(trip),
        is_public=trip.is_public,
        updated_at=trip.updated_at,
    )


@router.post(
    "",
    response_model=CreateTripResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new trip",
    responses={
        401: {"description": "Not authenticated"},
        422: {"description": "Validation error"},
    },
)
async def create_trip(
    body: CreateTripRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CreateTripResponse:
    """
    Create a new trip in PENDING status.

    The trip is saved but no itinerary is generated.
    The trip preferences are stored atomically with the trip record.
    """
    service = TripService(db)
    trip = await service.create_trip(user_id=current_user.id, data=body)

    return CreateTripResponse(
        trip_id=trip.id,
        status=trip.status,
    )


@router.get(
    "",
    response_model=PaginatedResponse[TripSummary],
    status_code=status.HTTP_200_OK,
    summary="List the authenticated user's trips",
    responses={401: {"description": "Not authenticated"}},
)
async def list_trips(
    page: int = Query(default=1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    status_filter: Optional[str] = Query(
        default=None,
        alias="status",
        description="Filter by trip status",
    ),
    sort_by: str = Query(
        default="created_at",
        description="Sort field: created_at | departure_date | total_budget",
    ),
    sort_desc: bool = Query(default=True, description="Sort descending if true"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[TripSummary]:
    """
    Paginated list of the authenticated user's trips.

    Supports filtering by status and sorting by multiple fields.
    """
    service = TripService(db)
    params = TripListParams(
        page=page,
        page_size=page_size,
        status=status_filter,
        sort_by=sort_by,
        sort_desc=sort_desc,
    )
    trips, total = await service.list_trips(user_id=current_user.id, params=params)

    return PaginatedResponse[TripSummary](
        items=[_to_trip_summary(t) for t in trips],
        meta=PaginationMeta.compute(total=total, page=page, page_size=page_size),
    )


@router.get(
    "/{trip_id}",
    response_model=TripDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a specific trip by ID",
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Trip belongs to another user"},
        404: {"description": "Trip not found"},
    },
)
async def get_trip(
    trip_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TripDetailResponse:
    """Retrieve a specific trip by ID. Only the owning user may access it."""
    service = TripService(db)
    trip = await service.get_trip(trip_id=trip_id, user_id=current_user.id)
    response = _to_trip_response(trip)
    if trip.status == TripStatus.COMPLETED.value:
        latest = await ItineraryRepository(db).get_by_trip_id(trip.id)
        if latest:
            response.itinerary_id = latest.id
    return response


@router.patch("/{trip_id}", response_model=TripDetailResponse)
@router.put(
    "/{trip_id}",
    response_model=TripDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a trip",
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Trip belongs to another user or is not PENDING"},
        404: {"description": "Trip not found"},
    },
)
async def update_trip(
    trip_id: UUID,
    body: UpdateTripRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TripDetailResponse:
    """
    Update a PENDING trip's fields.

    Only trips in PENDING status can be updated.
    All fields are optional — only provided values are changed.
    """
    service = TripService(db)
    trip = await service.update_trip(
        trip_id=trip_id, user_id=current_user.id, data=body
    )
    return _to_trip_response(trip)


@router.delete(
    "/{trip_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a trip (soft delete)",
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Trip belongs to another user"},
        404: {"description": "Trip not found"},
    },
)
async def delete_trip(
    trip_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """
    Soft-delete a trip.

    The trip is marked as deleted and will no longer appear in list results.
    This operation is irreversible via the API.
    """
    service = TripService(db)
    await service.delete_trip(trip_id=trip_id, user_id=current_user.id)


@router.patch(
    "/{trip_id}/reset",
    response_model=CreateTripResponse,
    status_code=status.HTTP_200_OK,
    summary="Reset a FAILED trip back to PENDING for re-generation",
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Trip belongs to another user"},
        404: {"description": "Trip not found"},
        409: {"description": "Trip is not in FAILED status"},
    },
)
async def reset_failed_trip(
    trip_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CreateTripResponse:
    """
    Reset a FAILED trip to PENDING status so generation can be retried.

    State machine: FAILED → PENDING only.
    All other status transitions are rejected with 409.

    User-entered trip data (destination, dates, budget, preferences) is
    fully preserved. Only the status field is changed.
    """
    from api.exceptions import TripOwnershipError, ResourceNotFoundError  # noqa: PLC0415
    from sqlalchemy import select  # noqa: PLC0415

    log = logger.bind(trip_id=str(trip_id), user_id=str(current_user.id))

    # Load the trip, enforcing ownership
    result = await db.execute(
        select(Trip).where(
            Trip.id == trip_id,
            Trip.user_id == current_user.id,
            Trip.deleted_at.is_(None),
        )
    )
    trip = result.scalar_one_or_none()

    if trip is None:
        log.warning("reset_trip_not_found")
        raise ResourceNotFoundError(detail="Trip not found.")

    # State machine guard: only FAILED → PENDING is allowed
    if trip.status != TripStatus.FAILED.value:
        log.warning("reset_trip_invalid_state", current_status=trip.status)
        from fastapi import HTTPException  # noqa: PLC0415
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Only FAILED trips can be reset. "
                f"Current status: {trip.status!r}."
            ),
        )

    trip.status = TripStatus.PENDING.value
    await db.commit()
    await db.refresh(trip)

    log.info("reset_trip_success", new_status=trip.status)

    return CreateTripResponse(
        trip_id=trip.id,
        status=trip.status,
        message="Trip has been reset to PENDING. You may now retry generation.",
    )
