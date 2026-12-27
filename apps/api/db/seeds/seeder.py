"""
Seeder — writes seed data to the database idempotently.

Idempotency strategy:
  Each seed record has a unique (source, external_id) pair.
  - If no record exists → INSERT
  - If record exists → UPDATE (refreshes data, useful after content changes)
  - After each entity insert/update → UPSERT into content_catalogue

The seeder never deletes records. Run with force=True to force updates
even when records already exist.

Usage:
  from db.seeds.seeder import run_seed
  result = await run_seed(db, force=False)
  print(result)  # SeedResult(hotels=19, restaurants=23, attractions=23, ...)
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.seeds.seed_data import (
    ALL_ATTRACTIONS,
    ALL_HOTELS,
    ALL_RESTAURANTS,
    AttractionSeed,
    HotelSeed,
    RestaurantSeed,
)
from models import Attraction, ContentCatalogue, Hotel, Restaurant

logger = structlog.get_logger(__name__)

SOURCE = "seed"


@dataclass
class SeedResult:
    hotels_inserted: int = 0
    hotels_updated: int = 0
    hotels_skipped: int = 0
    restaurants_inserted: int = 0
    restaurants_updated: int = 0
    restaurants_skipped: int = 0
    attractions_inserted: int = 0
    attractions_updated: int = 0
    attractions_skipped: int = 0
    catalogue_upserted: int = 0
    duration_seconds: float = 0.0
    errors: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        return (
            f"Hotels: {self.hotels_inserted} inserted, {self.hotels_updated} updated, "
            f"{self.hotels_skipped} skipped\n"
            f"Restaurants: {self.restaurants_inserted} inserted, {self.restaurants_updated} updated, "
            f"{self.restaurants_skipped} skipped\n"
            f"Attractions: {self.attractions_inserted} inserted, {self.attractions_updated} updated, "
            f"{self.attractions_skipped} skipped\n"
            f"Catalogue: {self.catalogue_upserted} upserted\n"
            f"Duration: {self.duration_seconds:.2f}s"
        )


async def run_seed(
    db: AsyncSession,
    *,
    force: bool = False,
) -> SeedResult:
    """
    Run the full catalogue seed.

    Args:
        db:    Async SQLAlchemy session (caller commits or rolls back).
        force: If True, update existing records. If False, skip them.

    Returns:
        SeedResult with counts.
    """
    result = SeedResult()
    start = time.monotonic()

    logger.info("seed_started", force=force)

    # Hotels
    for hotel_data in ALL_HOTELS:
        try:
            hotel, action = await _upsert_hotel(db, hotel_data, force=force)
            _count_action(result, "hotels", action)
            if action != "skipped":
                await _upsert_catalogue(db, hotel, "hotel", hotel_data)
                result.catalogue_upserted += 1
        except Exception as exc:
            msg = f"Hotel {hotel_data.external_id}: {exc}"
            result.errors.append(msg)
            logger.warning("seed_error", entity="hotel", external_id=hotel_data.external_id, error=str(exc))

    # Restaurants
    for rest_data in ALL_RESTAURANTS:
        try:
            restaurant, action = await _upsert_restaurant(db, rest_data, force=force)
            _count_action(result, "restaurants", action)
            if action != "skipped":
                await _upsert_catalogue(db, restaurant, "restaurant", rest_data)
                result.catalogue_upserted += 1
        except Exception as exc:
            msg = f"Restaurant {rest_data.external_id}: {exc}"
            result.errors.append(msg)
            logger.warning("seed_error", entity="restaurant", external_id=rest_data.external_id, error=str(exc))

    # Attractions
    for attr_data in ALL_ATTRACTIONS:
        try:
            attraction, action = await _upsert_attraction(db, attr_data, force=force)
            _count_action(result, "attractions", action)
            if action != "skipped":
                await _upsert_catalogue(db, attraction, "attraction", attr_data)
                result.catalogue_upserted += 1
        except Exception as exc:
            msg = f"Attraction {attr_data.external_id}: {exc}"
            result.errors.append(msg)
            logger.warning("seed_error", entity="attraction", external_id=attr_data.external_id, error=str(exc))

    await db.commit()

    result.duration_seconds = time.monotonic() - start
    logger.info(
        "seed_completed",
        duration=round(result.duration_seconds, 2),
        errors=len(result.errors),
    )
    return result


# ---------------------------------------------------------------------------
# Entity upsert helpers
# ---------------------------------------------------------------------------

async def _upsert_hotel(
    db: AsyncSession, data: HotelSeed, *, force: bool
) -> tuple[Hotel, str]:
    """Return (hotel, action) where action is 'inserted' | 'updated' | 'skipped'."""
    existing = await _find_hotel(db, data.external_id)

    if existing:
        if not force:
            return existing, "skipped"
        _apply_hotel_fields(existing, data)
        await db.flush()
        return existing, "updated"

    hotel = Hotel(
        source=SOURCE,
        external_id=data.external_id,
    )
    _apply_hotel_fields(hotel, data)
    db.add(hotel)
    await db.flush()
    return hotel, "inserted"


async def _find_hotel(db: AsyncSession, external_id: str) -> Optional[Hotel]:
    r = await db.execute(
        select(Hotel).where(
            Hotel.source == SOURCE,
            Hotel.external_id == external_id,
        )
    )
    return r.scalar_one_or_none()


def _apply_hotel_fields(hotel: Hotel, data: HotelSeed) -> None:
    hotel.name = data.name
    hotel.city = data.city
    hotel.city_code = data.city_code
    hotel.state = data.state
    hotel.star_rating = data.star_rating
    hotel.price_bucket = data.price_bucket
    hotel.price_per_night_min = data.price_per_night_min
    hotel.price_per_night_max = data.price_per_night_max
    hotel.rating = data.rating
    hotel.review_count = data.review_count
    hotel.description = data.description
    hotel.latitude = data.latitude
    hotel.longitude = data.longitude
    hotel.address = data.address
    hotel.has_wifi = data.has_wifi
    hotel.has_ac = data.has_ac
    hotel.has_pool = data.has_pool
    hotel.has_gym = data.has_gym
    hotel.has_restaurant = data.has_restaurant
    hotel.has_parking = data.has_parking
    hotel.is_pet_friendly = data.is_pet_friendly
    hotel.serves_vegetarian = data.serves_vegetarian
    hotel.chain_name = data.chain_name
    hotel.tags = data.tags
    hotel.attributes = data.attributes
    hotel.is_active = True


async def _upsert_restaurant(
    db: AsyncSession, data: RestaurantSeed, *, force: bool
) -> tuple[Restaurant, str]:
    existing = await _find_restaurant(db, data.external_id)

    if existing:
        if not force:
            return existing, "skipped"
        _apply_restaurant_fields(existing, data)
        await db.flush()
        return existing, "updated"

    restaurant = Restaurant(source=SOURCE, external_id=data.external_id)
    _apply_restaurant_fields(restaurant, data)
    db.add(restaurant)
    await db.flush()
    return restaurant, "inserted"


async def _find_restaurant(db: AsyncSession, external_id: str) -> Optional[Restaurant]:
    r = await db.execute(
        select(Restaurant).where(
            Restaurant.source == SOURCE,
            Restaurant.external_id == external_id,
        )
    )
    return r.scalar_one_or_none()


def _apply_restaurant_fields(r: Restaurant, data: RestaurantSeed) -> None:
    r.name = data.name
    r.city = data.city
    r.city_code = data.city_code
    r.state = data.state
    r.price_bucket = data.price_bucket
    r.avg_cost_for_two = data.avg_cost_for_two
    r.rating = data.rating
    r.review_count = data.review_count
    r.cuisines = data.cuisines
    r.description = data.description
    r.latitude = data.latitude
    r.longitude = data.longitude
    r.is_vegetarian = data.is_vegetarian
    r.is_vegan_friendly = data.is_vegan_friendly
    r.is_jain_friendly = data.is_jain_friendly
    r.is_halal = data.is_halal
    r.is_gluten_free = data.is_gluten_free
    r.serves_breakfast = data.serves_breakfast
    r.serves_lunch = data.serves_lunch
    r.serves_dinner = data.serves_dinner
    r.is_open_sundays = data.is_open_sundays
    r.tags = data.tags
    r.attributes = data.attributes
    r.is_active = True


async def _upsert_attraction(
    db: AsyncSession, data: AttractionSeed, *, force: bool
) -> tuple[Attraction, str]:
    existing = await _find_attraction(db, data.external_id)

    if existing:
        if not force:
            return existing, "skipped"
        _apply_attraction_fields(existing, data)
        await db.flush()
        return existing, "updated"

    attraction = Attraction(source=SOURCE, external_id=data.external_id)
    _apply_attraction_fields(attraction, data)
    db.add(attraction)
    await db.flush()
    return attraction, "inserted"


async def _find_attraction(db: AsyncSession, external_id: str) -> Optional[Attraction]:
    r = await db.execute(
        select(Attraction).where(
            Attraction.source == SOURCE,
            Attraction.external_id == external_id,
        )
    )
    return r.scalar_one_or_none()


def _apply_attraction_fields(a: Attraction, data: AttractionSeed) -> None:
    a.name = data.name
    a.city = data.city
    a.city_code = data.city_code
    a.state = data.state
    a.category = data.category
    a.entry_fee = data.entry_fee
    a.rating = data.rating
    a.review_count = data.review_count
    a.avg_duration_hours = data.avg_duration_hours
    a.description = data.description
    a.latitude = data.latitude
    a.longitude = data.longitude
    a.photography_score = data.photography_score
    a.best_time_of_day = data.best_time_of_day
    a.best_season = data.best_season
    a.is_wheelchair_accessible = data.is_wheelchair_accessible
    a.requires_booking = data.requires_booking
    a.tags = data.tags
    a.attributes = data.attributes
    a.opening_hours = data.opening_hours
    a.is_active = True


async def _upsert_catalogue(
    db: AsyncSession,
    entity: Hotel | Restaurant | Attraction,
    content_type: str,
    data: HotelSeed | RestaurantSeed | AttractionSeed,
) -> ContentCatalogue:
    """
    Upsert a ContentCatalogue entry for a seeded entity.

    Uses the (content_type, ref_id) unique constraint for idempotency.
    """
    existing = await db.execute(
        select(ContentCatalogue).where(
            ContentCatalogue.content_type == content_type,
            ContentCatalogue.ref_id == entity.id,
        )
    )
    cat = existing.scalar_one_or_none()

    price_bucket = getattr(data, "price_bucket", None)
    tags = getattr(data, "tags", [])

    if cat:
        cat.name = data.name
        cat.city = data.city
        cat.city_code = data.city_code
        cat.description = data.description
        cat.rating = getattr(data, "rating", None)
        cat.price_bucket = price_bucket
        cat.tags = tags
        cat.latitude = data.latitude
        cat.longitude = data.longitude
        cat.is_active = True
    else:
        cat = ContentCatalogue(
            content_type=content_type,
            ref_id=entity.id,
            name=data.name,
            city=data.city,
            city_code=data.city_code,
            description=data.description,
            rating=getattr(data, "rating", None),
            price_bucket=price_bucket,
            tags=tags,
            latitude=data.latitude,
            longitude=data.longitude,
            is_active=True,
        )
        db.add(cat)

    await db.flush()
    return cat


def _count_action(result: SeedResult, entity: str, action: str) -> None:
    """Increment the right counter on the SeedResult."""
    attr = f"{entity}_{action}"
    if hasattr(result, attr):
        setattr(result, attr, getattr(result, attr) + 1)
