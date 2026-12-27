"""
Common API response envelope schemas.

Generic wrappers used across all endpoints for consistency.
Every list endpoint returns PaginatedResponse[T].
Every error returns ErrorResponse (handled by FastAPI exception handlers in Phase 2).
"""

from typing import Generic, Optional, TypeVar

from pydantic import Field

from schemas.base import APIBaseModel

T = TypeVar("T")


class PaginatedResponse(APIBaseModel, Generic[T]):
    """
    Standard paginated list response.

    All list endpoints return this shape. Clients should use
    `meta.total_pages` to determine if more pages exist.
    """

    items: list[T]
    meta: "PaginationMeta"


class PaginationMeta(APIBaseModel):
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
    total: int = Field(ge=0)
    total_pages: int = Field(ge=0)

    @classmethod
    def compute(cls, total: int, page: int, page_size: int) -> "PaginationMeta":
        import math
        return cls(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=math.ceil(total / page_size) if page_size > 0 else 0,
        )


class ErrorDetail(APIBaseModel):
    """Single field validation error (mirrors FastAPI's 422 response body)."""

    loc: list[str | int]
    msg: str
    type: str


class ErrorResponse(APIBaseModel):
    """
    Standard error envelope returned for all 4xx/5xx responses.

    Used by the global exception handler registered in main.py (Phase 2).
    `request_id` is echoed from X-Request-Id for support lookups.
    """

    detail: str | list[ErrorDetail]
    code: Optional[str] = Field(
        default=None,
        description="Machine-readable error code for the frontend to act on.",
    )
    request_id: Optional[str] = None


# Rebuild PaginatedResponse to resolve forward references
PaginatedResponse.model_rebuild()
