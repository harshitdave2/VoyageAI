"""
Itinerary endpoints — GET /api/v1/itinerary/{itinerary_id}

Provides access to generated itineraries.
Enforces authentication and user ownership of the underlying trip.
"""

from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies import get_current_user, get_db
from models import User
from repositories.itinerary_repository import ItineraryRepository
from repositories.trip_repository import TripRepository

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["Itinerary"])


@router.get("/{itinerary_id}", status_code=status.HTTP_200_OK)
async def get_itinerary(
    itinerary_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Fetch an itinerary by its primary key UUID.

    Verifies that the itinerary exists and belongs to the authenticated user's trip.
    """
    itinerary_repo = ItineraryRepository(db)
    trip_repo = TripRepository(db)

    itinerary = await itinerary_repo.get_by_id(itinerary_id)
    if not itinerary:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Itinerary not found",
        )

    # Verify ownership of the associated trip
    trip = await trip_repo.get_by_id_and_user(itinerary.trip_id, current_user.id)
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this itinerary",
        )

    # Process day_plans so they adhere to frontend DayPlan structure
    raw_days = itinerary.day_plans or []
    formatted_days = []
    for d in raw_days:
        day_dict = dict(d)
        # Ensure 'day' field exists (mapped from 'day_number')
        day_dict["day"] = day_dict.get("day") or day_dict.get("day_number", 1)
        day_dict["meals"] = day_dict.get("meals") or []
        day_dict["attractions"] = day_dict.get("attractions") or []
        day_dict["hotel"] = day_dict.get("hotel") or None
        day_dict["transport"] = day_dict.get("transport") or None
        day_dict["estimated_daily_cost"] = str(day_dict.get("daily_cost_total", "0"))
        day_dict["ai_notes"] = day_dict.get("ai_notes") or ""

        # Normalize activities
        raw_activities = day_dict.get("activities", [])
        formatted_activities = []
        for act in raw_activities:
            act_dict = dict(act)
            act_dict["cost"] = str(act_dict.get("cost", "0"))
            act_dict["location"] = act_dict.get("location") or act_dict.get("location_name")
            act_dict["notes"] = act_dict.get("notes") or None
            formatted_activities.append(act_dict)
        day_dict["activities"] = formatted_activities

        formatted_days.append(day_dict)

    meta = dict(itinerary.generation_meta or {})
    planning = meta.pop("planning", {})
    meta.update(
        total_tokens=(meta.get("prompt_tokens") or 0) + (meta.get("completion_tokens") or 0),
        prompt_version=meta.get("itinerary_prompt"), cost_usd=meta.get("cost_usd"),
    )
    return {
        "itinerary_id": str(itinerary.id),
        "trip_id": str(itinerary.trip_id),
        "day_plans": formatted_days,
        "outbound_transport": planning.get("outbound_transport"),
        "return_transport": None,
        "budget_allocation": planning.get("budget_allocation") or {
            "total_budget": str(trip.total_budget), "currency": trip.currency,
            "transport_budget": str(itinerary.transport_cost or 0),
            "hotel_per_night": f"{(itinerary.accommodation_cost or 0) / max(1, trip.num_days - 1):.2f}",
            "food_per_day": f"{(itinerary.food_cost or 0) / trip.num_days:.2f}",
            "activities_per_day": f"{(itinerary.activities_cost or 0) / trip.num_days:.2f}",
            "misc_per_day": f"{(itinerary.misc_cost or 0) / trip.num_days:.2f}",
            "buffer_amount": "0", "price_bucket": "", "daily_breakdown": [],
            "is_feasible": (itinerary.total_cost_estimate or 0) <= trip.total_budget,
            "feasibility_message": "Estimated from saved costs. Original allocation unavailable.",
        },
        "ai_explanation": itinerary.ai_explanation or "",
        "total_cost_estimate": str(itinerary.total_cost_estimate or 0),
        "transport_cost": str(itinerary.transport_cost or 0),
        "accommodation_cost": str(itinerary.accommodation_cost or 0),
        "food_cost": str(itinerary.food_cost or 0),
        "activities_cost": str(itinerary.activities_cost or 0),
        "generation_meta": meta,
        "recommendation_context": None,
        "version": itinerary.version or 1,
        "parent_itinerary_id": str(itinerary.parent_version) if itinerary.parent_version else None,
        "replan_trigger": None,
        "changed_constraints": None,
        "created_at": itinerary.created_at.isoformat() if itinerary.created_at else "",
    }
