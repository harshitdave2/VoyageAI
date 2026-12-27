"""
Generation endpoint — Phase 8B.

POST /api/v1/generate

Thin router: validates ownership, locks the trip (SELECT FOR UPDATE),
transitions status to GENERATING, and delegates to GenerationOrchestrator.

The response is a StreamingResponse with text/event-stream content type.
SSE chunks are formatted by format_sse_event() from schemas/streaming.py.

Concurrency protection (Architecture Change #3):
  - Uses ItineraryRepository.lock_trip_for_generation() with SELECT FOR UPDATE.
  - If a second request arrives while the first is generating, the DB lock
    blocks until the first transaction completes, then the status check
    detects GENERATING and returns 409 Conflict.
"""

from config import settings
from fastapi import HTTPException
from services.ai.provider.openai import OpenAIProvider

import structlog
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from api.exceptions import (
    AppException,
    AuthorizationError,
    ResourceNotFoundError,
    TripOwnershipError,
)
from dependencies import get_db
from dependencies.auth import get_current_user
from models import User
from repositories.itinerary_repository import ItineraryRepository
from schemas.api.generate import GenerateRequest
from schemas.enums import TripStatus
from services.ai.prompts.registry import create_default_registry
from services.ai.prompts.renderer import PromptRenderer
from services.ai.provider.base import LLMProvider
from services.ai.provider.route_samples import route_samples
from services.ai.provider.dev_responses import build_pipeline_responses
from services.ai.provider.mock import MockLLMProvider
from services.generation.orchestrator import GenerationOrchestrator

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["Generation"])


class GenerationConflictError(AppException):
    """Raised when a trip is not in PENDING status for generation."""

    status_code = 409
    default_detail = "Trip is not in a state that allows generation."
    default_code = "GENERATION_CONFLICT"


def _get_llm_provider(num_days: int, destination: str, trip=None) -> LLMProvider:
    """Use samples only outside production and only when no key is configured."""
    if settings.openai_api_key.strip():
        return OpenAIProvider.from_settings()
    if settings.is_production:
        raise HTTPException(status_code=503, detail="Itinerary generation is not configured.")
    responses = route_samples(trip) if trip is not None else build_pipeline_responses(num_days=num_days, destination=destination)
    return MockLLMProvider(responses=responses)


@router.post(
    "",
    summary="Generate itinerary",
    description=(
        "Start AI itinerary generation for a trip. "
        "Returns a Server-Sent Events stream with generation progress and results."
    ),
    response_class=StreamingResponse,
)
async def generate_itinerary(
    request: GenerateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Generate an AI itinerary for the specified trip.

    The endpoint:
      1. Locks the trip row (SELECT FOR UPDATE) to prevent concurrent generation.
      2. Validates ownership and trip status (must be PENDING).
      3. Transitions trip status → GENERATING.
      4. Returns a streaming SSE response with generation progress.

    The SSE stream emits StatusChunk, DayChunk, ExplanationChunk, and
    DoneChunk events. On error, an ErrorChunk is emitted and the trip
    status is set to FAILED.

    Returns 409 Conflict if the trip is already generating or completed.
    """
    trip_id = request.trip_id

    log = logger.bind(trip_id=str(trip_id), user_id=str(user.id))
    log.info("generate_request_received")

    # 1. Lock trip with SELECT FOR UPDATE (Architecture Change #3)
    repo = ItineraryRepository(db)
    trip = await repo.lock_trip_for_generation(trip_id, user.id)

    if trip is None:
        # Could be not found OR ownership mismatch — check which
        from repositories.trip_repository import TripRepository  # noqa: PLC0415
        trip_repo = TripRepository(db)
        exists = await trip_repo.get_by_id(trip_id)
        if not exists:
            raise ResourceNotFoundError(f"Trip {trip_id} not found.")
        raise TripOwnershipError()

    # 2. Validate trip status — must be PENDING
    if trip.status != TripStatus.PENDING.value:
        raise GenerationConflictError(
            f"Trip is in '{trip.status}' status. "
            f"Only PENDING trips can start generation.",
        )

    # 3. Build orchestrator and return SSE stream
    provider = _get_llm_provider(
        num_days=trip.num_days,
        destination=trip.destination_city,
        trip=trip,
    )
    renderer = PromptRenderer()
    registry = create_default_registry()

    orchestrator = GenerationOrchestrator(
        provider=provider,
        renderer=renderer,
        registry=registry,
    )

    # 4. Transition to GENERATING
    await repo.set_trip_generating(trip)
    await db.commit()

    log.info("generation_starting", status="generating")

    return StreamingResponse(
        orchestrator.generate(trip, db),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
