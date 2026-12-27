"""
TripRepository — data access for the trips table.

Key behaviors:
  - All queries automatically filter deleted_at IS NULL.
  - Ownership is NOT checked here — that is the service layer's job.
    The repository returns data; the service decides if the caller is allowed.
  - Pagination uses COUNT(*) + LIMIT/OFFSET (suitable for < 100k rows;
    keyset pagination should be added if trips table grows large).
"""

from typing import Optional
from uuid import UUID

import structlog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Trip
from schemas.enums import TripStatus

logger = structlog.get_logger(__name__)


class TripRepository:
    """Repository for Trip entity CRUD operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, trip_id: UUID) -> Optional[Trip]:
        """
        Fetch a non-deleted trip by UUID.

        Does NOT check ownership — the caller is responsible for
        verifying trip.user_id == current_user.id.
        """
        result = await self.db.execute(
            select(Trip).where(
                Trip.id == trip_id,
                Trip.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def get_by_id_and_user(
        self, trip_id: UUID, user_id: UUID
    ) -> Optional[Trip]:
        """
        Fetch a trip, enforcing ownership at the DB level.

        Returns None if the trip does not exist, is deleted,
        or belongs to a different user.
        """
        result = await self.db.execute(
            select(Trip).where(
                Trip.id == trip_id,
                Trip.user_id == user_id,
                Trip.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        user_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
        status_filter: Optional[str] = None,
        sort_by: str = "created_at",
        sort_desc: bool = True,
    ) -> tuple[list[Trip], int]:
        """
        Paginated, filtered list of trips for a user.

        Args:
            user_id:       Owning user's UUID.
            page:          1-indexed page number.
            page_size:     Records per page (max 100).
            status_filter: If set, only return trips with this status.
            sort_by:       Column to sort by. Allowed: created_at, departure_date, total_budget.
            sort_desc:     True for descending (newest first), False for ascending.

        Returns:
            A tuple of (list of Trip objects, total count matching the filter).
        """
        # Allowlist sort columns to prevent injection
        allowed_sort_columns = {
            "created_at": Trip.created_at,
            "departure_date": Trip.departure_date,
            "total_budget": Trip.total_budget,
        }
        sort_col = allowed_sort_columns.get(sort_by, Trip.created_at)

        base_filter = [
            Trip.user_id == user_id,
            Trip.deleted_at.is_(None),
        ]
        if status_filter:
            base_filter.append(Trip.status == status_filter)

        # Total count
        count_result = await self.db.execute(
            select(func.count()).select_from(Trip).where(*base_filter)
        )
        total = count_result.scalar_one()

        # Data query
        order_expr = sort_col.desc() if sort_desc else sort_col.asc()
        offset = (page - 1) * page_size
        data_result = await self.db.execute(
            select(Trip)
            .where(*base_filter)
            .order_by(order_expr)
            .limit(page_size)
            .offset(offset)
        )
        trips = list(data_result.scalars().all())

        return trips, total

    async def create(
        self,
        user_id: UUID,
        origin_city: str,
        origin_city_code: Optional[str],
        destination_city: str,
        destination_city_code: Optional[str],
        departure_date,
        return_date,
        num_days: int,
        total_budget,
        currency: str,
        transport_modes: list[str],
        dietary_prefs: list[str],
        interests: list[str],
        num_travelers: int,
        raw_request: Optional[dict] = None,
    ) -> Trip:
        """
        Create a new trip record in PENDING status.

        Does NOT create TripPreferences — that is done by TripPreferenceRepository
        in the same transaction by TripService.
        """
        trip = Trip(
            user_id=user_id,
            origin_city=origin_city,
            origin_city_code=origin_city_code,
            destination_city=destination_city,
            destination_city_code=destination_city_code,
            departure_date=departure_date,
            return_date=return_date,
            num_days=num_days,
            total_budget=total_budget,
            currency=currency,
            transport_modes=transport_modes,
            dietary_prefs=dietary_prefs,
            interests=interests,
            num_travelers=num_travelers,
            status=TripStatus.PENDING.value,
            raw_request=raw_request,
        )
        self.db.add(trip)
        await self.db.flush()
        logger.info(
            "trip_created",
            trip_id=str(trip.id),
            user_id=str(user_id),
            route=f"{origin_city}→{destination_city}",
        )
        return trip

    async def update(self, trip: Trip, **fields) -> Trip:
        """
        Apply field updates to a trip.

        Only non-None values are applied.
        """
        for key, value in fields.items():
            if value is not None and hasattr(trip, key):
                setattr(trip, key, value)
        await self.db.flush()
        return trip

    async def soft_delete(self, trip: Trip) -> None:
        """
        Soft-delete a trip by setting deleted_at.

        The trip will no longer appear in list queries or ownership checks.
        """
        from datetime import datetime, timezone
        trip.deleted_at = datetime.now(tz=timezone.utc)
        await self.db.flush()
        logger.info("trip_soft_deleted", trip_id=str(trip.id))
