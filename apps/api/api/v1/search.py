"""
Search API endpoints.

Public endpoints (no auth required):
  GET /search/cities?q=goa           → City autocomplete
  GET /search/catalogue?q=fort&city=Goa → Content search across all types
  GET /search/cities/{city}/summary  → City catalogue coverage stats
"""

from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies import get_db
from schemas.api.recommendations_api import (
    CatalogueSearchItem,
    CatalogueSearchResponse,
    CitySummaryResponse,
    CitySearchResult,
)
from services.search_service import SearchService

router = APIRouter(tags=["Search"])


@router.get(
    "/cities",
    response_model=list[CitySearchResult],
    summary="Search supported Indian cities",
    description=(
        "Returns autocomplete suggestions for city names. Prefix matches "
        "are returned first, followed by substring matches. Used for the "
        "trip destination input field."
    ),
)
async def search_cities(
    q: Annotated[
        str,
        Query(description="City name or partial name", examples=["goa"], min_length=1, max_length=100),
    ],
    limit: int = Query(default=10, ge=1, le=30),
    db: AsyncSession = Depends(get_db),
) -> list[CitySearchResult]:
    service = SearchService(db)
    cities = service.search_cities(q, limit=limit)
    return [
        CitySearchResult(
            name=c.name,
            code=c.code,
            state=c.state,
            country=c.country,
            latitude=c.latitude,
            longitude=c.longitude,
            city_type=c.city_type,
        )
        for c in cities
    ]


@router.get(
    "/catalogue",
    response_model=CatalogueSearchResponse,
    summary="Search the content catalogue",
    description=(
        "Full-text search across hotels, restaurants, and attractions. "
        "Optionally filter by city and/or content type. Results are ordered "
        "by rating descending."
    ),
)
async def search_catalogue(
    q: Annotated[
        str,
        Query(description="Search term (name or description)", examples=["taj"], min_length=1, max_length=200),
    ],
    city: Optional[str] = Query(default=None, description="Filter by city name"),
    type: Optional[str] = Query(default=None, alias="type", description="Filter by type: 'hotel' | 'restaurant' | 'attraction'"),
    limit: int = Query(default=20, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
) -> CatalogueSearchResponse:
    service = SearchService(db)
    items = await service.search_catalogue(
        query=q, city=city, content_type=type, limit=limit
    )
    return CatalogueSearchResponse(
        query=q,
        city_filter=city,
        type_filter=type,
        results=[
            CatalogueSearchItem(
                id=item.id,
                content_type=item.content_type,
                name=item.name,
                city=item.city,
                rating=item.rating,
                price_bucket=item.price_bucket,
                description=item.description,
                tags=item.tags,
            )
            for item in items
        ],
        result_count=len(items),
    )


@router.get(
    "/cities/{city}/summary",
    response_model=CitySummaryResponse,
    summary="Get content catalogue summary for a city",
    description=(
        "Returns counts of available hotels, restaurants, and attractions "
        "in the catalogue for a given city. Used by the frontend to show "
        "coverage badges before a trip is created."
    ),
)
async def get_city_summary(
    city: Annotated[str, Path(description="City name", examples=["Goa"])],
    db: AsyncSession = Depends(get_db),
) -> CitySummaryResponse:
    service = SearchService(db)
    summary = await service.get_city_summary(city)
    return CitySummaryResponse(
        city=summary.city,
        hotels=summary.hotels,
        restaurants=summary.restaurants,
        attractions=summary.attractions,
        total=summary.hotels + summary.restaurants + summary.attractions,
        is_seeded=summary.is_seeded,
    )
