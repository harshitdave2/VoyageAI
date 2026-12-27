"""
Auth API contract schemas — Phase 3.

Request/response shapes for:
  POST /auth/register  → RegisterResponse
  POST /auth/login     → TokenResponse
  POST /auth/refresh   → TokenResponse
  POST /auth/logout    → 204
  GET  /auth/me        → UserResponse
  GET  /profile        → ProfileResponse
  PUT  /profile        → ProfileResponse

Separation rationale:
  - TokenResponse is for token grants (login, refresh).
  - RegisterResponse wraps the user + tokens so the client is immediately
    authenticated after registration without a second login call.
  - UserResponse is the safe read-side user shape (no password hash).
  - ProfileResponse exposes travel preferences.
"""

from datetime import datetime
from typing import Annotated, List, Optional
from uuid import UUID

from pydantic import EmailStr, Field, field_validator

from schemas.base import APIBaseModel
from schemas.enums import (
    AccommodationStyle,
    DietaryPreference,
    SeatClass,
    TransportMode,
    TravelInterest,
    TravelerPace,
)


# ---------------------------------------------------------------------------
# Auth requests
# ---------------------------------------------------------------------------

class RegisterRequest(APIBaseModel):
    """POST /api/v1/auth/register — create a new user account."""

    email: EmailStr
    password: Annotated[
        str,
        Field(
            min_length=8,
            max_length=128,
            description=(
                "Password must be at least 8 characters. "
                "Must contain uppercase, lowercase, and a digit."
            ),
        ),
    ]
    full_name: Annotated[
        str,
        Field(min_length=1, max_length=255, description="Display name."),
    ]

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Password must fit within 72 UTF-8 bytes.")
        errors = []
        if not any(c.isupper() for c in v):
            errors.append("at least one uppercase letter")
        if not any(c.islower() for c in v):
            errors.append("at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            errors.append("at least one digit")
        if errors:
            raise ValueError(
                f"Password must contain: {', '.join(errors)}."
            )
        return v


class LoginRequest(APIBaseModel):
    """POST /api/v1/auth/login — authenticate and receive tokens."""

    email: EmailStr
    password: str


class RefreshRequest(APIBaseModel):
    """POST /api/v1/auth/refresh — exchange refresh token for new access token."""

    refresh_token: Optional[str] = None


class LogoutRequest(APIBaseModel):
    """POST /api/v1/auth/logout — revoke the current refresh token."""

    refresh_token: Optional[str] = None


class PasswordChangeRequest(APIBaseModel):
    """POST /api/v1/auth/password — change password."""

    current_password: str
    new_password: Annotated[str, Field(min_length=8, max_length=128)]

    @field_validator("new_password")
    @classmethod
    def passwords_must_differ(cls, v: str, info) -> str:
        if "current_password" in (info.data or {}) and v == info.data["current_password"]:
            raise ValueError("New password must be different from the current password.")
        return v


# ---------------------------------------------------------------------------
# Auth responses
# ---------------------------------------------------------------------------

class TokenResponse(APIBaseModel):
    """
    Successful token grant response (login or refresh).

    access_token:  Short-lived JWT (30 min). Sent in Authorization header.
    refresh_token: Long-lived opaque token (30 days). Client stores securely.
    expires_in:    Access token lifetime in seconds.
    token_type:    Always 'bearer'.
    """

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Access token lifetime in seconds.")


class UserResponse(APIBaseModel):
    """
    Safe user identity response — never includes hashed_password.

    Returned by GET /auth/me and embedded in RegisterResponse.
    """

    id: UUID
    email: str
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    role: str
    is_verified: bool
    created_at: datetime


class RegisterResponse(APIBaseModel):
    """
    POST /auth/register success response.

    Returns both the user and tokens so the client is immediately
    authenticated without a follow-up login call.
    """

    user: UserResponse
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


# ---------------------------------------------------------------------------
# Profile schemas
# ---------------------------------------------------------------------------

class ProfileUpdateRequest(APIBaseModel):
    """
    PUT /profile — update long-term travel preferences.

    All fields are optional: only provided fields are updated.
    Omitting a field leaves the stored value unchanged.
    """

    dietary_restrictions: Optional[List[DietaryPreference]] = None
    accommodation_style: Optional[AccommodationStyle] = None
    preferred_hotel_rating: Optional[Annotated[int, Field(ge=1, le=5)]] = None
    pace: Optional[TravelerPace] = None
    interests: Optional[List[TravelInterest]] = None
    mobility_requirements: Optional[List[str]] = None
    preferred_transport: Optional[List[TransportMode]] = None
    seat_class_preference: Optional[SeatClass] = None
    default_budget_currency: Optional[Annotated[str, Field(min_length=3, max_length=3)]] = None
    default_daily_budget: Optional[Annotated[float, Field(gt=0)]] = None
    home_city: Optional[str] = None
    home_city_code: Optional[str] = None


class ProfileResponse(APIBaseModel):
    """
    GET/PUT /profile — full profile read response.

    Returns the complete stored preferences for the authenticated user.
    """

    id: UUID
    user_id: UUID
    dietary_restrictions: List[str]
    accommodation_style: Optional[str] = None
    preferred_hotel_rating: Optional[int] = None
    pace: Optional[str] = None
    interests: List[str]
    mobility_requirements: List[str]
    preferred_transport: List[str]
    seat_class_preference: Optional[str] = None
    default_budget_currency: str
    default_daily_budget: Optional[float] = None
    home_city: Optional[str] = None
    home_city_code: Optional[str] = None
    created_at: datetime
    updated_at: datetime
