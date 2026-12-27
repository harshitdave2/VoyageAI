"""
Profile routes — GET/PUT /profile

Travel preference profile management for the authenticated user.
"""

import structlog
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies import get_db, get_current_user
from models import User
from schemas.api.auth import ProfileResponse, ProfileUpdateRequest
from services.profile_service import ProfileService

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["Profile"])


def _to_profile_response(profile) -> ProfileResponse:
    """Convert a UserProfile ORM object to a ProfileResponse."""
    return ProfileResponse(
        id=profile.id,
        user_id=profile.user_id,
        dietary_restrictions=profile.dietary_restrictions or [],
        accommodation_style=profile.accommodation_style,
        preferred_hotel_rating=profile.preferred_hotel_rating,
        pace=profile.pace,
        interests=profile.interests or [],
        mobility_requirements=profile.mobility_requirements or [],
        preferred_transport=profile.preferred_transport or [],
        seat_class_preference=profile.seat_class_preference,
        default_budget_currency=profile.default_budget_currency,
        default_daily_budget=float(profile.default_daily_budget)
            if profile.default_daily_budget else None,
        home_city=profile.home_city,
        home_city_code=profile.home_city_code,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.get(
    "",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Get the authenticated user's travel profile",
    responses={
        401: {"description": "Not authenticated"},
        404: {"description": "Profile not yet created"},
    },
)
async def get_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProfileResponse:
    """
    Retrieve the authenticated user's long-term travel preferences.

    Returns 404 until the user creates a profile via PUT /profile.
    """
    service = ProfileService(db)
    profile = await service.get_profile(current_user.id)
    return _to_profile_response(profile)


@router.put(
    "",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Create or update the authenticated user's travel profile",
    responses={
        401: {"description": "Not authenticated"},
    },
)
async def update_profile(
    body: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProfileResponse:
    """
    Create or update the travel profile.

    All fields are optional — only provided fields are updated.
    Creates the profile on first call.
    """
    service = ProfileService(db)
    profile = await service.upsert_profile(current_user.id, body)
    return _to_profile_response(profile)
