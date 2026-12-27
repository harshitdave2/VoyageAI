"""
SearchService — city search, catalogue search, city summary.

This service is intentionally thin:
  - City search is against an in-memory static catalogue (no DB round-trip)
  - Catalogue search delegates to CatalogueRepository.search_catalogue()
  - City summary fetches counts from ContentCatalogue groupby

All search is case-insensitive and supports partial matches.
For production, city search should move to a dedicated search index (Elasticsearch
or pg_trgm). The static catalogue covers the MVP scope.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from db.seeds.seed_data import CITY_CATALOGUE
from models import ContentCatalogue
from repositories.catalogue_repository import CatalogueRepository


# ---------------------------------------------------------------------------
# Output types
# ---------------------------------------------------------------------------

@dataclass
class CityResult:
    """Autocomplete result for a city search."""
    name: str
    code: str
    state: str
    country: str
    latitude: Decimal
    longitude: Decimal
    city_type: str   # 'beach destination', 'heritage city', etc.


@dataclass
class CatalogueSearchResult:
    """Result from a catalogue content search."""
    id: str
    content_type: str
    name: str
    city: str
    rating: Optional[Decimal]
    price_bucket: Optional[str]
    description: Optional[str]
    tags: list[str]


@dataclass
class CitySummary:
    """Overview of what's in the catalogue for a given city."""
    city: str
    hotels: int
    restaurants: int
    attractions: int
    is_seeded: bool   # True if any content exists


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class SearchService:
    """Handles city and catalogue search operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = CatalogueRepository(db)

    def search_cities(
        self,
        query: str,
        *,
        limit: int = 10,
    ) -> list[CityResult]:
        """
        Search supported Indian cities by name prefix or substring.

        Args:
            query: Partial city name (case-insensitive).
            limit: Maximum results to return.

        Returns:
            List of CityResult ordered by relevance (exact prefix first).
        """
        query_lower = query.lower().strip()
        if not query_lower:
            return []

        # Prioritise prefix matches over substring matches
        prefix_matches = []
        substring_matches = []

        for city in CITY_CATALOGUE:
            name_lower = city["name"].lower()
            code_lower = city["code"].lower()

            if name_lower.startswith(query_lower) or code_lower.startswith(query_lower):
                prefix_matches.append(city)
            elif query_lower in name_lower or query_lower in city["state"].lower():
                substring_matches.append(city)

        results = (prefix_matches + substring_matches)[:limit]

        return [
            CityResult(
                name=c["name"],
                code=c["code"],
                state=c["state"],
                country=c["country"],
                latitude=Decimal(c["latitude"]),
                longitude=Decimal(c["longitude"]),
                city_type=c.get("type", ""),
            )
            for c in results
        ]

    async def search_catalogue(
        self,
        query: str,
        *,
        city: Optional[str] = None,
        content_type: Optional[str] = None,
        limit: int = 20,
    ) -> list[CatalogueSearchResult]:
        """
        Search the ContentCatalogue by name/description substring.

        Args:
            query:        Search term.
            city:         Optional city filter.
            content_type: Optional type filter.
            limit:        Maximum results.

        Returns:
            List of CatalogueSearchResult ordered by rating desc.
        """
        items = await self.repo.search_catalogue(
            query=query,
            city=city,
            content_type=content_type,
            limit=limit,
        )

        return [
            CatalogueSearchResult(
                id=str(item.id),
                content_type=item.content_type,
                name=item.name,
                city=item.city,
                rating=item.rating,
                price_bucket=item.price_bucket,
                description=item.description,
                tags=item.tags or [],
            )
            for item in items
        ]

    async def get_city_summary(self, city: str) -> CitySummary:
        """
        Return counts of content available in the catalogue for a city.

        Used by the frontend to display catalogue coverage badges.
        """
        stats = await self.repo.get_city_stats(city)
        return CitySummary(
            city=city,
            hotels=stats.get("hotel", 0),
            restaurants=stats.get("restaurant", 0),
            attractions=stats.get("attraction", 0),
            is_seeded=(sum(stats.values()) > 0),
        )
