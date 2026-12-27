"""
Auth routes — POST /auth/register, /login, /refresh, /logout, GET /auth/me

All routes in this module handle their own request/response shaping.
Business logic stays in AuthService; these handlers are thin.

Security headers:
  - refresh_token is returned in both the JSON body and as an httpOnly cookie.
    The JSON body allows native mobile clients to store it.
    The cookie allows browser-based clients to use it without JavaScript access.
  - The cookie is SameSite=strict to prevent CSRF on the refresh endpoint.
"""

import structlog
from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from dependencies import get_db, get_current_user
from models import User
from schemas.api.auth import (
    LoginRequest,
    LogoutRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    UserResponse,
)
from services.auth_service import AuthService

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["Auth"])

# Refresh token cookie name (shared with frontend)
_REFRESH_COOKIE = "refresh_token"
_ACCESS_TOKEN_SECONDS = settings.jwt_access_token_expire_minutes * 60


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    """
    Set the refresh token as an httpOnly, SameSite=strict cookie.

    The cookie is not accessible via JavaScript (httpOnly), preventing
    XSS attacks from reading the token.
    """
    response.set_cookie(
        key=_REFRESH_COOKIE,
        value=refresh_token,
        httponly=True,
        secure=settings.is_production,   # HTTPS-only in prod
        samesite="strict",
        max_age=settings.jwt_refresh_token_expire_days * 86400,
        path="/",                        # Site-wide so Next.js middleware can read it
    )


def _clear_refresh_cookie(response: Response) -> None:
    """Remove the refresh token cookie."""
    response.delete_cookie(key=_REFRESH_COOKIE, path="/")


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    responses={
        409: {"description": "Email already registered"},
        422: {"description": "Validation error"},
    },
)
async def register(
    request: Request,
    body: RegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> RegisterResponse:
    """
    Create a new account and immediately issue access + refresh tokens.

    The client can immediately make authenticated requests without
    a follow-up login call.
    """
    service = AuthService(db)
    user, access_token, refresh_token = await service.register(
        email=body.email,
        password=body.password,
        full_name=body.full_name,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )

    _set_refresh_cookie(response, refresh_token)

    return RegisterResponse(
        user=UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            avatar_url=user.avatar_url,
            role=user.role,
            is_verified=user.is_verified,
            created_at=user.created_at,
        ),
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=_ACCESS_TOKEN_SECONDS,
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate and receive tokens",
    responses={
        401: {"description": "Invalid credentials"},
    },
)
async def login(
    request: Request,
    body: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Authenticate with email + password and receive a JWT access token."""
    service = AuthService(db)
    _, access_token, refresh_token = await service.login(
        email=body.email,
        password=body.password,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )

    _set_refresh_cookie(response, refresh_token)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=_ACCESS_TOKEN_SECONDS,
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Rotate refresh token and get new access token",
    responses={
        401: {"description": "Refresh token invalid or expired"},
    },
)
async def refresh_tokens(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    body: RefreshRequest | None = None,
) -> TokenResponse:
    """
    Exchange a valid refresh token for a new access + refresh token pair.

    The old refresh token is immediately revoked (token rotation).

    Token source priority:
      1. httpOnly cookie ``refresh_token`` — used by browser clients.
         The cookie is sent automatically; JS never touches the token value.
      2. JSON request body — fallback for native/mobile clients.
    """
    from api.exceptions import AuthenticationError as _AuthError

    refresh_token_plaintext = (
        request.cookies.get(_REFRESH_COOKIE)
        or (body.refresh_token if body else None)
    )
    if not refresh_token_plaintext:
        raise _AuthError(
            "No refresh token provided. "
            "Send via the refresh_token cookie or request body.",
            code="NO_REFRESH_TOKEN",
        )

    service = AuthService(db)
    access_token, refresh_token = await service.refresh_tokens(
        refresh_token_plaintext=refresh_token_plaintext,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )

    _set_refresh_cookie(response, refresh_token)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=_ACCESS_TOKEN_SECONDS,
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke refresh token and clear session",
)
async def logout(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    body: LogoutRequest | None = None,
) -> None:
    """
    Revoke the provided refresh token and clear the auth cookie.

    Token source priority:
      1. httpOnly cookie ``refresh_token`` — browser clients.
      2. JSON request body — mobile/native clients.

    Idempotent — safe to call multiple times.
    """
    refresh_token_plaintext = (
        request.cookies.get(_REFRESH_COOKIE)
        or (body.refresh_token if body else None)
    )
    if refresh_token_plaintext:
        service = AuthService(db)
        await service.logout(refresh_token_plaintext=refresh_token_plaintext)

    _clear_refresh_cookie(response)


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get the authenticated user's profile",
    responses={
        401: {"description": "Not authenticated"},
    },
)
async def get_me(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Return the authenticated user's identity information."""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        avatar_url=current_user.avatar_url,
        role=current_user.role,
        is_verified=current_user.is_verified,
        created_at=current_user.created_at,
    )
