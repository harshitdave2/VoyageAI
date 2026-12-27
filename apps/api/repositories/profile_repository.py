"""
ProfileRepository — data access for the user_profiles table.

Each user has at most one profile (1:1). The profile is created
on first PUT /profile and updated thereafter.
"""

from typing import Any, Optional
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import UserProfile

logger = structlog.get_logger(__name__)


class ProfileRepository:
    """Repository for UserProfile entity operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_user_id(self, user_id: UUID) -> Optional[UserProfile]:
        """
        Fetch the profile for a user.

        Returns None if the user has not yet created a profile.
        """
        result = await self.db.execute(
            select(UserProfile).where(UserProfile.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def create(self, user_id: UUID, **fields: Any) -> UserProfile:
        """
        Create a new profile for a user.

        Args:
            user_id: The owning user's UUID.
            **fields: Profile field values to set (must match UserProfile columns).

        Returns:
            The new UserProfile ORM object (flushed, not committed).
        """
        profile = UserProfile(user_id=user_id, **fields)
        self.db.add(profile)
        await self.db.flush()
        logger.info("profile_created", user_id=str(user_id))
        return profile

    async def update(self, profile: UserProfile, **fields: Any) -> UserProfile:
        """
        Apply field updates to an existing profile.

        Only non-None values from **fields are applied — allows callers
        to pass the full ProfileUpdateRequest dict and skip unset fields.

        Args:
            profile: The UserProfile ORM object to update.
            **fields: Column name → value pairs to update.

        Returns:
            The updated UserProfile (not yet committed).
        """
        for key, value in fields.items():
            if value is not None and hasattr(profile, key):
                setattr(profile, key, value)
        await self.db.flush()
        logger.info("profile_updated", user_id=str(profile.user_id))
        return profile
