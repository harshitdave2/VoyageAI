"""
ProfileService — user travel profile management.

The profile is lazily created on the first PUT /profile request.
GET /profile returns 404 until the user creates a profile.
"""

from uuid import UUID

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from api.exceptions import ResourceNotFoundError
from models import UserProfile
from repositories.profile_repository import ProfileRepository
from schemas.api.auth import ProfileUpdateRequest

logger = structlog.get_logger(__name__)


class ProfileService:
    """Business logic for user travel preference profiles."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.profile_repo = ProfileRepository(db)

    async def get_profile(self, user_id: UUID) -> UserProfile:
        """
        Retrieve the travel profile for a user.

        Args:
            user_id: The authenticated user's UUID.

        Returns:
            UserProfile ORM object.

        Raises:
            ResourceNotFoundError: If the user has not yet created a profile.
        """
        profile = await self.profile_repo.get_by_user_id(user_id)
        if not profile:
            raise ResourceNotFoundError(
                "Profile not found. Create your profile using PUT /profile."
            )
        return profile

    async def upsert_profile(
        self, user_id: UUID, data: ProfileUpdateRequest
    ) -> UserProfile:
        """
        Create or update the travel profile.

        If no profile exists, one is created with the provided fields.
        If a profile exists, only the non-None provided fields are updated.

        Args:
            user_id: The authenticated user's UUID.
            data:    Profile field updates from the request.

        Returns:
            The created or updated UserProfile.
        """
        # Build a dict of non-None updates for partial update semantics
        update_fields = {
            key: value
            for key, value in data.model_dump(exclude_unset=True).items()
            if value is not None
        }

        # Normalise enum values to strings for storage
        def _to_str_list(lst):
            return [str(v) for v in lst] if lst else []

        str_list_fields = [
            "dietary_restrictions",
            "interests",
            "mobility_requirements",
            "preferred_transport",
        ]
        for field in str_list_fields:
            if field in update_fields:
                update_fields[field] = _to_str_list(update_fields[field])

        if "accommodation_style" in update_fields:
            update_fields["accommodation_style"] = str(update_fields["accommodation_style"])
        if "pace" in update_fields:
            update_fields["pace"] = str(update_fields["pace"])
        if "seat_class_preference" in update_fields:
            update_fields["seat_class_preference"] = str(update_fields["seat_class_preference"])
        if "default_budget_currency" in update_fields:
            update_fields["default_budget_currency"] = update_fields["default_budget_currency"].upper()

        existing = await self.profile_repo.get_by_user_id(user_id)
        if existing:
            profile = await self.profile_repo.update(existing, **update_fields)
        else:
            profile = await self.profile_repo.create(user_id, **update_fields)

        await self.db.commit()
        await self.db.refresh(profile)

        logger.info("profile_upserted", user_id=str(user_id))
        return profile
