"""
Auth dependencies — FastAPI Depends() factories for route protection.

Usage in route handlers:

    from dependencies.auth import get_current_user, require_role

    @router.get("/protected")
    async def protected(user: User = Depends(get_current_user)):
        ...

    @router.get("/admin-only")
    async def admin(user: User = Depends(require_role("admin"))):
        ...

The extraction chain is:
  1. get_current_user()
       → extracts Bearer token from Authorization header
       → decodes + validates JWT
       → loads User from DB
       → asserts user is active
  2. require_role("premium", "admin")
       → wraps get_current_user
       → checks user.role against allowlist
  3. get_optional_user()
       → same as get_current_user but returns None instead of 401
       → used for public endpoints that optionally show extra data to authenticated users
"""

from typing import Optional

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from api.exceptions import AuthenticationError, AuthorizationError, InvalidTokenError
from dependencies import get_db
from models import User
from repositories.user_repository import UserRepository
from utils.jwt import decode_access_token

# HTTPBearer extracts the token from the Authorization: Bearer <token> header.
# auto_error=False means it returns None instead of raising 401 when the header
# is missing — we handle the None case ourselves for better error messages.
_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Dependency: extract and validate the JWT, return the authenticated User.

    Raises:
        AuthenticationError: If the Authorization header is missing.
        InvalidTokenError:   If the token is malformed, expired, or invalid.
        AuthenticationError: If the user no longer exists or is inactive.
    """
    if credentials is None:
        raise AuthenticationError(
            "Missing authentication token. "
            "Provide an 'Authorization: Bearer <token>' header.",
            code="NO_TOKEN",
        )

    payload = decode_access_token(credentials.credentials)

    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(payload.user_id)

    if not user:
        raise AuthenticationError("User account not found.", code="USER_NOT_FOUND")

    if not user.is_active:
        raise AuthenticationError(
            "Your account has been deactivated.", code="ACCOUNT_INACTIVE"
        )

    return user


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """
    Dependency: return the User if authenticated, or None for anonymous requests.

    Used on public endpoints (e.g. shared trip view) that show extra data
    to authenticated users.
    """
    if credentials is None:
        return None

    try:
        payload = decode_access_token(credentials.credentials)
        user_repo = UserRepository(db)
        return await user_repo.get_by_id(payload.user_id)
    except (AuthenticationError, InvalidTokenError):
        return None


def require_role(*roles: str):
    """
    Dependency factory: restrict access to users with specific roles.

    Usage:
        @router.delete("/admin-resource")
        async def delete(user: User = Depends(require_role("admin"))):
            ...

    Args:
        *roles: One or more allowed role strings ('user', 'premium', 'admin').

    Returns:
        A FastAPI dependency function.
    """

    async def _check_role(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise AuthorizationError(
                f"This action requires one of the following roles: {', '.join(roles)}. "
                f"Your current role is '{user.role}'."
            )
        return user

    return _check_role
