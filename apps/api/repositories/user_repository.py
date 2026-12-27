"""
UserRepository — data access for the users table.

All database interactions for User records live here.
Services call this; they never call SQLAlchemy directly.

Pattern:
  - Every method takes an AsyncSession as the first argument.
  - Methods return ORM objects or None; they never return dicts.
  - Commits are the caller's responsibility (service layer commits
    after coordinating multiple repository calls).
"""

from typing import Optional
from uuid import UUID

import structlog
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models import User

logger = structlog.get_logger(__name__)


class UserRepository:
    """Repository for User entity CRUD operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, user_id: UUID) -> Optional[User]:
        """
        Fetch an active user by UUID.

        Returns None if the user does not exist or is soft-deleted.
        """
        result = await self.db.execute(
            select(User).where(
                User.id == user_id,
                User.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Fetch an active user by email address.

        Email lookup is case-insensitive (email is stored lowercase via
        Pydantic's EmailStr normalisation).
        Returns None if not found or soft-deleted.
        """
        result = await self.db.execute(
            select(User).where(
                User.email == email.lower(),
                User.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def email_exists(self, email: str) -> bool:
        """
        Check if an email is already registered (including soft-deleted).

        Used during registration to prevent creating a duplicate account.
        We check ALL rows (including deleted) to prevent re-registration
        of a deleted email — a potential account takeover vector.
        """
        result = await self.db.execute(
            select(User.id).where(User.email == email.lower())
        )
        return result.scalar_one_or_none() is not None

    async def create(
        self,
        email: str,
        hashed_password: Optional[str],
        full_name: Optional[str] = None,
        oauth_provider: Optional[str] = None,
        oauth_provider_id: Optional[str] = None,
    ) -> User:
        """
        Insert a new user record.

        Does NOT commit — the caller (AuthService) commits after
        creating the user and potentially other records in the same
        transaction.

        Args:
            email:            Normalised (lowercase) email address.
            hashed_password:  bcrypt hash. None for OAuth users.
            full_name:        Display name.
            oauth_provider:   Provider name ('google', 'github', etc.).
            oauth_provider_id: Provider's user ID.

        Returns:
            The newly created User ORM object (not yet committed).
        """
        user = User(
            email=email.lower(),
            hashed_password=hashed_password,
            full_name=full_name,
            oauth_provider=oauth_provider,
            oauth_provider_id=oauth_provider_id,
        )
        self.db.add(user)
        await self.db.flush()  # Assigns user.id without committing
        logger.info("user_created", user_id=str(user.id), email=email)
        return user

    async def update_last_login(self, user_id: UUID) -> None:
        """
        Set last_login_at to now().

        Fired after every successful authentication. Uses a targeted UPDATE
        rather than loading the full User object.
        """
        from sqlalchemy import func as sqlfunc
        await self.db.execute(
            update(User)
            .where(User.id == user_id)
            .values(last_login_at=sqlfunc.now())
        )

    async def set_verified(self, user_id: UUID) -> None:
        """Mark the user's email as verified."""
        await self.db.execute(
            update(User)
            .where(User.id == user_id)
            .values(is_verified=True)
        )

    async def soft_delete(self, user: User) -> None:
        """
        Soft-delete a user account.

        Sets deleted_at to now(). The record is retained for GDPR audit.
        Also deactivates the account so all auth checks fail immediately.
        """
        from sqlalchemy import func as sqlfunc
        await self.db.execute(
            update(User)
            .where(User.id == user.id)
            .values(deleted_at=sqlfunc.now(), is_active=False)
        )
        logger.info("user_soft_deleted", user_id=str(user.id))
