"""
AuthService — authentication and session management.

Responsibilities:
  - Register new users (hash password, check for duplicates)
  - Authenticate users (verify password, create token pair)
  - Rotate refresh tokens (revoke old, issue new)
  - Revoke sessions (logout)

Security design:
  - Passwords are hashed with bcrypt (cost factor in settings.bcrypt_rounds)
  - Refresh tokens are random 32-byte URL-safe strings; only their
    SHA-256 hash is stored in the database
  - Token rotation: each refresh call revokes the incoming token and
    issues a new pair (prevents replay attacks)
  - Email enumeration: both "email taken" and "wrong password" paths
    have the same response shape; the distinction is in HTTP status code
    (409 vs 401), not in the message body
  - Inactive accounts are rejected at login, not at token validation

Token flow:
  register() / login() → (access_token, refresh_token_plaintext)
  refresh()            → (new_access_token, new_refresh_token_plaintext)
  logout()             → None (refresh token revoked)
"""

import asyncio
from typing import Optional
from uuid import UUID

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from api.exceptions import (
    AuthenticationError,
    InvalidTokenError,
    UserAlreadyExistsError,
)
from config import settings
from repositories.token_repository import TokenRepository
from repositories.user_repository import UserRepository
from utils.jwt import create_access_token
from utils.security import (
    generate_secure_token,
    generate_token_hash,
    hash_password,
    verify_password,
)

logger = structlog.get_logger(__name__)


class AuthService:
    """Handles all authentication and session lifecycle operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.token_repo = TokenRepository(db)

    async def register(
        self,
        email: str,
        password: str,
        full_name: Optional[str] = None,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> tuple:
        """
        Create a new user account and immediately issue a token pair.

        Args:
            email:      User-supplied email (will be lowercased).
            password:   Plaintext password (will be hashed, never stored).
            full_name:  Display name.
            user_agent: For audit logging on the refresh token.
            ip_address: For audit logging on the refresh token.

        Returns:
            Tuple of (User, access_token: str, refresh_token: str)

        Raises:
            UserAlreadyExistsError: If the email is already registered.
        """
        # Check for duplicate — includes soft-deleted accounts
        if await self.user_repo.email_exists(email):
            raise UserAlreadyExistsError()

        # Hash password before any DB writes
        hashed = await asyncio.to_thread(hash_password, password)

        # Create user
        user = await self.user_repo.create(
            email=email,
            hashed_password=hashed,
            full_name=full_name,
        )

        # Issue token pair in same transaction
        access_token, refresh_token = await self._issue_token_pair(
            user_id=user.id,
            role=user.role,
            user_agent=user_agent,
            ip_address=ip_address,
        )

        await self.db.commit()
        await self.db.refresh(user)

        logger.info("user_registered", user_id=str(user.id), email=email)
        return user, access_token, refresh_token

    async def login(
        self,
        email: str,
        password: str,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> tuple:
        """
        Authenticate a user and issue a token pair.

        Args:
            email:    User-supplied email.
            password: Plaintext password to verify.

        Returns:
            Tuple of (User, access_token: str, refresh_token: str)

        Raises:
            AuthenticationError: For invalid credentials or inactive account.
        """
        user = await self.user_repo.get_by_email(email)

        # Deliberate: we always call verify_password even if user is None
        # to prevent timing-based email enumeration.
        dummy_hash = "$2b$12$mYRZ.q9nd9jOeazaslHpw.7zgTxtzlJsYiBmZdEi/kb6NYehtFxKS"
        password_to_check = user.hashed_password if user else dummy_hash

        is_valid = await asyncio.to_thread(verify_password, password, password_to_check)

        if not user or not is_valid:
            raise AuthenticationError("Invalid email or password.")

        if not user.is_active:
            raise AuthenticationError("This account has been deactivated.")

        if user.hashed_password is None:
            raise AuthenticationError(
                "This account uses social login. Please use your OAuth provider."
            )

        # Update last_login in same transaction
        await self.user_repo.update_last_login(user.id)

        access_token, refresh_token = await self._issue_token_pair(
            user_id=user.id,
            role=user.role,
            user_agent=user_agent,
            ip_address=ip_address,
        )

        await self.db.commit()
        await self.db.refresh(user)

        logger.info("user_logged_in", user_id=str(user.id))
        return user, access_token, refresh_token

    async def refresh_tokens(
        self,
        refresh_token_plaintext: str,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> tuple[str, str]:
        """
        Rotate a refresh token: revoke the old one, issue a new pair.

        Implements strict token rotation — a reused refresh token
        (already revoked) raises InvalidTokenError. This detects token theft:
        if an attacker uses a stolen token after the legitimate user already
        refreshed, the mismatch reveals the compromise.

        Args:
            refresh_token_plaintext: The client's current refresh token.

        Returns:
            Tuple of (new_access_token: str, new_refresh_token: str)

        Raises:
            InvalidTokenError: If the token is invalid, expired, or revoked.
        """
        stored_token = await self.token_repo.get_by_plaintext(refresh_token_plaintext)
        if not stored_token:
            raise InvalidTokenError("Refresh token is invalid or has expired.")

        # Load the user — they must still be active
        user = await self.user_repo.get_by_id(stored_token.user_id)
        if not user or not user.is_active:
            raise InvalidTokenError("Account is no longer active.")

        # Revoke the incoming token immediately
        await self.token_repo.revoke(stored_token)

        # Issue new pair
        access_token, refresh_token = await self._issue_token_pair(
            user_id=user.id,
            role=user.role,
            user_agent=user_agent,
            ip_address=ip_address,
        )

        await self.db.commit()

        logger.info("tokens_rotated", user_id=str(user.id))
        return access_token, refresh_token

    async def logout(self, refresh_token_plaintext: str) -> None:
        """
        Revoke a refresh token (log out the current session).

        If the token is already invalid, this is a no-op — idempotent
        so clients can safely retry on network errors.

        Args:
            refresh_token_plaintext: The client's refresh token to invalidate.
        """
        stored_token = await self.token_repo.get_by_plaintext(refresh_token_plaintext)
        if stored_token:
            await self.token_repo.revoke(stored_token)
            await self.db.commit()
            logger.info("user_logged_out", user_id=str(stored_token.user_id))

    # ---------------------------------------------------------------------------
    # Internal helpers
    # ---------------------------------------------------------------------------

    async def _issue_token_pair(
        self,
        user_id: UUID,
        role: str,
        user_agent: Optional[str],
        ip_address: Optional[str],
    ) -> tuple[str, str]:
        """
        Create an access token + refresh token and persist the refresh token hash.

        Internal method — called by register(), login(), and refresh_tokens().

        Returns:
            Tuple of (access_token: str, refresh_token_plaintext: str)
        """
        # Access token: short-lived JWT
        access_token = create_access_token(user_id=user_id, role=role)

        # Refresh token: random opaque string; hash stored in DB
        refresh_token_plaintext = generate_secure_token()
        refresh_token_hash = generate_token_hash(refresh_token_plaintext)

        await self.token_repo.create(
            user_id=user_id,
            token_hash=refresh_token_hash,
            user_agent=user_agent,
            ip_address=ip_address,
        )

        return access_token, refresh_token_plaintext
