"""
TripPreferenceRepository — data access for the trip_preferences table.

1:1 with trips. Created in the same transaction as the trip itself.
"""

from typing import Any, Optional
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import TripPreferences

logger = structlog.get_logger(__name__)


class TripPreferenceRepository:
    """Repository for TripPreferences entity operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_trip_id(self, trip_id: UUID) -> Optional[TripPreferences]:
        """Fetch the preferences for a specific trip."""
        result = await self.db.execute(
            select(TripPreferences).where(TripPreferences.trip_id == trip_id)
        )
        return result.scalar_one_or_none()

    async def create(self, trip_id: UUID, **fields: Any) -> TripPreferences:
        """
        Create preferences for a trip.

        Called by TripService.create_trip() in the same transaction
        as the Trip record creation.
        """
        prefs = TripPreferences(trip_id=trip_id, **fields)
        self.db.add(prefs)
        await self.db.flush()
        logger.info("trip_preferences_created", trip_id=str(trip_id))
        return prefs

    async def update(
        self, prefs: TripPreferences, **fields: Any
    ) -> TripPreferences:
        """
        Apply field updates to trip preferences.

        Only non-None values are applied so callers can pass a
        partial update dict without accidentally clearing stored fields.
        """
        for key, value in fields.items():
            if value is not None and hasattr(prefs, key):
                setattr(prefs, key, value)
        await self.db.flush()
        return prefs
