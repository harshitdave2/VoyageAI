"""
TokenRepository — data access for the refresh_tokens table.

Security model:
  - Plaintext refresh tokens are NEVER stored.
  - Only the SHA-256 hash is written to the database.
  - get_by_hash() accepts the plaintext token and hashes it before querying,
    so callers never have to think about hashing.
  - Revoked tokens are flagged (is_revoked=True) rather than deleted —
    required for security audit purposes.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

import structlog
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from models import RefreshToken
from utils.security import generate_token_hash

logger = structlog.get_logger(__name__)


class TokenRepository:
    """Repository for RefreshToken operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        user_id: UUID,
        token_hash: str,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> RefreshToken:
        """
        Store a new refresh token.

        Args:
            user_id:    The user this token belongs to.
            token_hash: SHA-256 hash of the plaintext refresh token.
            user_agent: Client user-agent for audit purposes.
            ip_address: Client IP address for audit purposes.

        Returns:
            The stored RefreshToken ORM object (flushed, not committed).
        """
        expires_at = datetime.now(tz=timezone.utc) + timedelta(
            days=settings.jwt_refresh_token_expire_days
        )
        token = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        self.db.add(token)
        await self.db.flush()
        return token

    async def get_by_plaintext(self, plaintext_token: str) -> Optional[RefreshToken]:
        """
        Look up a refresh token by its plaintext value.

        Hashes the token internally before querying. Returns None if
        the token does not exist, is revoked, or has expired.

        Args:
            plaintext_token: The token string received from the client.

        Returns:
            The matching RefreshToken, or None.
        """
        token_hash = generate_token_hash(plaintext_token)
        result = await self.db.execute(
            select(RefreshToken).where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.is_revoked.is_(False),
                RefreshToken.expires_at > datetime.now(tz=timezone.utc),
            )
        )
        return result.scalar_one_or_none()

    async def revoke(self, token: RefreshToken) -> None:
        """Mark a specific refresh token as revoked."""
        await self.db.execute(
            update(RefreshToken)
            .where(RefreshToken.id == token.id)
            .values(is_revoked=True)
        )
        logger.info("refresh_token_revoked", token_id=str(token.id))

    async def revoke_all_for_user(self, user_id: UUID) -> None:
        """
        Revoke all active refresh tokens for a user.

        Called on:
          - Logout (revoke current session only is also available)
          - Password change (invalidate all sessions)
          - Account deactivation
        """
        await self.db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.is_revoked.is_(False),
            )
            .values(is_revoked=True)
        )
        logger.info("all_refresh_tokens_revoked", user_id=str(user_id))

    async def cleanup_expired(self) -> int:
        """
        Delete expired and revoked token rows.

        Safe to run periodically via a Celery beat task.
        Returns the number of rows deleted.
        """
        from sqlalchemy import delete, or_
        result = await self.db.execute(
            delete(RefreshToken).where(
                or_(
                    RefreshToken.expires_at < datetime.now(tz=timezone.utc),
                    RefreshToken.is_revoked.is_(True),
                )
            )
        )
        count = result.rowcount
        logger.info("expired_tokens_cleaned", count=count)
        return count
