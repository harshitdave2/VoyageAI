"""
CatalogueRepository — data access for Hotel, Restaurant, Attraction, ContentCatalogue.

Query design:
  - All queries filter is_active = True and use city as the primary partition key.
  - Array containment queries use SQLAlchemy's array operators for PG GIN indexes.
  - Dietary flags are applied as boolean AND filters (hard exclusion) —
    items that fail hard dietary constraints never reach the scorer.
  - Fuzzy name search uses ILIKE with a leading wildcard (not full-text yet;
    pg_trgm trigram search is a Phase 5 upgrade path).
  - All results are returned unsorted — the service layer / scorer ranks them.
    The repository's job is cheap pre-filtering, not ranking.

Limit defaults:
  - Hotels: 20 (ranking produces top-5 from these)
  - Restaurants: 30 (ranked and sampled per meal type)
  - Attractions: 25 (ranked and grouped by category)
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Attraction, ContentCatalogue, Hotel, Restaurant


class CatalogueRepository:
    """Repository for content catalogue read operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ---------------------------------------------------------------------------
    # Hotels
    # ---------------------------------------------------------------------------

    async def get_hotels(
        self,
        city: str,
        *,
        price_bucket: Optional[str] = None,
        min_rating: Optional[float] = None,
        min_stars: int = 1,
        max_price_per_night: Optional[Decimal] = None,
        require_wifi: bool = False,
        require_ac: bool = False,
        require_pool: bool = False,
        prefer_vegetarian: bool = False,
        limit: int = 20,
    ) -> list[Hotel]:
        """
        Fetch active hotels for a city with optional pre-filters.

        Pre-filters applied here are HARD constraints (boolean ≥).
        Soft preferences (style, price range) are left for the scorer.
        """
        conditions = [
            Hotel.city.ilike(city),
            Hotel.is_active.is_(True),
            Hotel.star_rating >= min_stars,
        ]

        if price_bucket:
            # Normalize mid_range / mid-range variants
            normalized = price_bucket.replace("_", "-")
            conditions.append(Hotel.price_bucket == normalized)

        if min_rating is not None:
            conditions.append(Hotel.rating >= Decimal(str(min_rating)))

        if max_price_per_night is not None:
            conditions.append(Hotel.price_per_night_min <= max_price_per_night)

        if require_wifi:
            conditions.append(Hotel.has_wifi.is_(True))

        if require_ac:
            conditions.append(Hotel.has_ac.is_(True))

        if require_pool:
            conditions.append(Hotel.has_pool.is_(True))

        if prefer_vegetarian:
            conditions.append(Hotel.serves_vegetarian.is_(True))

        result = await self.db.execute(
            select(Hotel).where(and_(*conditions)).limit(limit)
        )
        return list(result.scalars().all())

    # ---------------------------------------------------------------------------
    # Restaurants
    # ---------------------------------------------------------------------------

    async def get_restaurants(
        self,
        city: str,
        *,
        dietary_flags: Optional[list[str]] = None,
        meal_type: Optional[str] = None,
        price_bucket: Optional[str] = None,
        max_cost_for_two: Optional[Decimal] = None,
        min_rating: Optional[float] = None,
        limit: int = 30,
    ) -> list[Restaurant]:
        """
        Fetch active restaurants with hard dietary and meal-type filters.

        dietary_flags is a list of column names:
          ['is_vegetarian', 'is_halal', 'is_vegan_friendly', ...]
        All flags in the list must be True (AND logic).
        """
        conditions = [
            Restaurant.city.ilike(city),
            Restaurant.is_active.is_(True),
        ]

        # Hard dietary filters (AND logic)
        flag_columns = {
            "is_vegetarian": Restaurant.is_vegetarian,
            "is_vegan_friendly": Restaurant.is_vegan_friendly,
            "is_jain_friendly": Restaurant.is_jain_friendly,
            "is_halal": Restaurant.is_halal,
            "is_gluten_free": Restaurant.is_gluten_free,
        }
        for flag in (dietary_flags or []):
            col = flag_columns.get(flag)
            if col is not None:
                conditions.append(col.is_(True))

        # Meal type filter
        meal_columns = {
            "breakfast": Restaurant.serves_breakfast,
            "lunch": Restaurant.serves_lunch,
            "dinner": Restaurant.serves_dinner,
        }
        if meal_type and meal_type in meal_columns:
            conditions.append(meal_columns[meal_type].is_(True))

        if price_bucket:
            normalized = price_bucket.replace("_", "-")
            conditions.append(Restaurant.price_bucket == normalized)

        if max_cost_for_two is not None:
            conditions.append(Restaurant.avg_cost_for_two <= max_cost_for_two)

        if min_rating is not None:
            conditions.append(Restaurant.rating >= Decimal(str(min_rating)))

        result = await self.db.execute(
            select(Restaurant).where(and_(*conditions)).limit(limit)
        )
        return list(result.scalars().all())

    # ---------------------------------------------------------------------------
    # Attractions
    # ---------------------------------------------------------------------------

    async def get_attractions(
        self,
        city: str,
        *,
        categories: Optional[list[str]] = None,
        max_entry_fee: Optional[Decimal] = None,
        min_rating: Optional[float] = None,
        wheelchair_accessible: bool = False,
        limit: int = 25,
    ) -> list[Attraction]:
        """
        Fetch active attractions with optional category and budget pre-filters.

        categories: if provided, only returns attractions in those categories (OR logic).
        max_entry_fee: hard upper bound on entry fee.
        """
        conditions = [
            Attraction.city.ilike(city),
            Attraction.is_active.is_(True),
        ]

        if categories:
            conditions.append(Attraction.category.in_(categories))

        if max_entry_fee is not None:
            conditions.append(Attraction.entry_fee <= max_entry_fee)

        if min_rating is not None:
            conditions.append(Attraction.rating >= Decimal(str(min_rating)))

        if wheelchair_accessible:
            conditions.append(Attraction.is_wheelchair_accessible.is_(True))

        result = await self.db.execute(
            select(Attraction).where(and_(*conditions)).limit(limit)
        )
        return list(result.scalars().all())

    # ---------------------------------------------------------------------------
    # Unified content catalogue search
    # ---------------------------------------------------------------------------

    async def search_catalogue(
        self,
        query: str,
        *,
        city: Optional[str] = None,
        content_type: Optional[str] = None,
        limit: int = 20,
    ) -> list[ContentCatalogue]:
        """
        Fuzzy name/description search across the content catalogue.

        Uses ILIKE for case-insensitive substring matching.
        For production, upgrade to pg_trgm GIN index + similarity() function.

        Args:
            query:        Search term (name or partial name).
            city:         Optional city filter.
            content_type: Optional type filter ('hotel' | 'restaurant' | 'attraction').
            limit:        Maximum number of results.
        """
        conditions = [
            ContentCatalogue.is_active.is_(True),
            or_(
                ContentCatalogue.name.ilike(f"%{query}%"),
                ContentCatalogue.description.ilike(f"%{query}%"),
            ),
        ]

        if city:
            conditions.append(ContentCatalogue.city.ilike(city))

        if content_type:
            conditions.append(ContentCatalogue.content_type == content_type)

        result = await self.db.execute(
            select(ContentCatalogue)
            .where(and_(*conditions))
            .order_by(ContentCatalogue.rating.desc().nulls_last())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_ref_id(
        self, content_type: str, ref_id: UUID
    ) -> Optional[ContentCatalogue]:
        """Fetch a specific catalogue entry by its ref_id."""
        result = await self.db.execute(
            select(ContentCatalogue).where(
                ContentCatalogue.content_type == content_type,
                ContentCatalogue.ref_id == ref_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_city_stats(self, city: str) -> dict[str, int]:
        """
        Return counts of active catalogue items per type for a city.

        Used by SearchService.get_city_summary().
        """
        from sqlalchemy import func

        result = await self.db.execute(
            select(
                ContentCatalogue.content_type,
                func.count().label("count"),
            )
            .where(
                ContentCatalogue.city.ilike(city),
                ContentCatalogue.is_active.is_(True),
            )
            .group_by(ContentCatalogue.content_type)
        )
        return {row.content_type: row.count for row in result.all()}
