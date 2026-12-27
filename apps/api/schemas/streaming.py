"""
Server-Sent Events streaming chunk schemas.

Every SSE event sent during itinerary generation conforms to one of these
schemas. The `type` field is a discriminated union key — both Pydantic and
TypeScript can deserialise the correct subtype without a manual switch.

Wire format (each SSE event):
    data: {"type": "status", "message": "Finding transport...", ...}\n\n

Client-side usage:
    const chunk = JSON.parse(event.data) as ItineraryChunk;
    switch (chunk.type) {
        case "status": ...
        case "day":    ...
        ...
    }

Step numbering:
    The `step` / `total_steps` fields in StatusChunk allow the frontend
    to render a determinate progress bar. Total steps = ITINERARY_GENERATION_STEPS
    + num_days (one sub-step per day during day planning).
"""

from typing import Annotated, Any, Literal, Union

from pydantic import Field, TypeAdapter

from schemas.base import APIBaseModel
from schemas.budget import BudgetAllocation
from schemas.itinerary import DayPlan
from schemas.transport import TransportDecision


# ---------------------------------------------------------------------------
# Individual chunk types
# Each has a Literal `type` field that serves as the discriminator.
# ---------------------------------------------------------------------------

class StatusChunk(APIBaseModel):
    """Progress status update. Sent at each generation milestone."""

    type: Literal["status"] = "status"
    message: str = Field(description="Human-readable status message.")
    step: Annotated[int, Field(ge=1)]
    total_steps: Annotated[int, Field(ge=1)]

    @property
    def progress_pct(self) -> float:
        return round((self.step / self.total_steps) * 100, 1)


class TransportChunk(APIBaseModel):
    """Sent once when the transport decision is finalised."""

    type: Literal["transport"] = "transport"
    data: TransportDecision


class BudgetChunk(APIBaseModel):
    """Sent once when the budget allocation is computed."""

    type: Literal["budget"] = "budget"
    data: BudgetAllocation


class DayChunk(APIBaseModel):
    """Sent once per day as each day plan is completed by the AI."""

    type: Literal["day"] = "day"
    day: Annotated[int, Field(ge=1)]
    data: DayPlan


class ExplanationChunk(APIBaseModel):
    """
    Streaming text chunk for the AI's overall narrative.

    Unlike other chunks, the explanation may arrive in multiple
    ExplanationChunks (one per LLM token burst). The frontend should
    concatenate `text` values in order.
    """

    type: Literal["explanation"] = "explanation"
    text: str
    is_final: bool = Field(
        default=False,
        description="True on the last ExplanationChunk for this explanation block.",
    )


class DoneChunk(APIBaseModel):
    """Final chunk. Signals that the itinerary is saved and ready."""

    type: Literal["done"] = "done"
    trip_id: str
    itinerary_id: str


class ErrorChunk(APIBaseModel):
    """
    Sent when generation fails after retries.

    The SSE connection closes after this chunk.
    The `code` field maps to application error codes (Phase 2).
    """

    type: Literal["error"] = "error"
    message: str
    code: str = Field(
        description=(
            "Application error code. Examples: "
            "'llm_unavailable', 'budget_infeasible', 'route_not_found'."
        )
    )


class KeepAliveChunk(APIBaseModel):
    """
    Heartbeat chunk emitted every ~25s during long AI calls.

    Purpose:
      - Resets the client-side idle timeout timer so long AI operations
        (e.g. 30-day itinerary generation) are not aborted prematurely.
      - Keeps HTTP connections alive through proxies and load balancers
        that may close idle TCP connections.

    Client behaviour:
      - The SSE parser passes this to useGeneration.
      - useGeneration ignores it (no store mutation, no state change).
      - Its presence alone is sufficient to reset the idle timeout.
    """

    type: Literal["keepalive"] = "keepalive"


# ---------------------------------------------------------------------------
# Discriminated union — the canonical streaming type
# ---------------------------------------------------------------------------

ItineraryChunk = Annotated[
    Union[
        StatusChunk,
        TransportChunk,
        BudgetChunk,
        DayChunk,
        ExplanationChunk,
        DoneChunk,
        ErrorChunk,
        KeepAliveChunk,
    ],
    Field(discriminator="type"),
]
"""
Type alias for any valid SSE chunk.

Usage in FastAPI streaming endpoint:
    async def generate() -> AsyncGenerator[str, None]:
        chunk: ItineraryChunk = StatusChunk(message="Starting...", step=1, total_steps=5)
        yield format_sse_event(chunk)
"""

# TypeAdapter for runtime parsing of incoming chunk JSON strings.
# Use this when deserialising chunks on the client or in tests.
ItineraryChunkAdapter: TypeAdapter[Any] = TypeAdapter(ItineraryChunk)


# ---------------------------------------------------------------------------
# SSE formatting helper
# ---------------------------------------------------------------------------

def format_sse_event(chunk: Union[StatusChunk, TransportChunk, BudgetChunk,
                                   DayChunk, ExplanationChunk, DoneChunk, ErrorChunk,
                                   KeepAliveChunk],
                     event_name: str = "message") -> str:
    """
    Serialise a chunk to the SSE wire format.

    Output format:
        event: message\ndata: {...}\n\n

    The double newline terminates the event per the SSE spec.
    """
    data = chunk.model_dump_json(exclude_none=True)
    return f"event: {event_name}\ndata: {data}\n\n"


def format_sse_keepalive() -> str:
    """
    Emit a keepalive SSE event without constructing a full Pydantic model.

    Used by the orchestrator's background keepalive task. Pre-serialised
    to avoid JSON overhead on every heartbeat.
    """
    return 'event: message\ndata: {"type": "keepalive"}\n\n'
