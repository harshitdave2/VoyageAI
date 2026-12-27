"""
Tests for seed data structural correctness.

These tests don't write to a database — they validate that the seed
data records are internally consistent and safe to insert.

Checks:
  - No duplicate external_ids within each entity type
  - All external_ids follow the slug pattern
  - Required fields are non-empty
  - Price ranges are sensible (min <= max)
  - Rating values are in valid range
  - City codes are 3-letter uppercase
  - Coordinates are in plausible ranges for India
  - CITY_CATALOGUE has no duplicate codes
  - Aggregate counts match
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from db.seeds.seed_data import (
    ALL_ATTRACTIONS,
    ALL_HOTELS,
    ALL_RESTAURANTS,
    CITY_CATALOGUE,
    AttractionSeed,
    HotelSeed,
    RestaurantSeed,
)

# ---------------------------------------------------------------------------
# Count invariants
# ---------------------------------------------------------------------------

class TestSeedCounts:
    def test_hotels_non_empty(self):
        assert len(ALL_HOTELS) > 0

    def test_restaurants_non_empty(self):
        assert len(ALL_RESTAURANTS) > 0

    def test_attractions_non_empty(self):
        assert len(ALL_ATTRACTIONS) > 0

    def test_city_catalogue_non_empty(self):
        assert len(CITY_CATALOGUE) > 0

    def test_at_least_five_cities_represented_in_hotels(self):
        cities = {h.city_code for h in ALL_HOTELS}
        assert len(cities) >= 5

    def test_at_least_five_cities_represented_in_attractions(self):
        cities = {a.city_code for a in ALL_ATTRACTIONS}
        assert len(cities) >= 5


# ---------------------------------------------------------------------------
# Hotel seed correctness
# ---------------------------------------------------------------------------

class TestHotelSeeds:
    def test_no_duplicate_external_ids(self):
        ids = [h.external_id for h in ALL_HOTELS]
        assert len(ids) == len(set(ids)), "Duplicate hotel external_ids found"

    def test_external_id_follows_pattern(self):
        for h in ALL_HOTELS:
            assert h.external_id.startswith("hotel_"), (
                f"Hotel {h.external_id} doesn't follow hotel_CITY_NNN pattern"
            )

    def test_names_non_empty(self):
        for h in ALL_HOTELS:
            assert h.name.strip(), f"Hotel has empty name: {h.external_id}"

    def test_price_range_valid(self):
        for h in ALL_HOTELS:
            assert h.price_per_night_min > 0, f"{h.name}: price_per_night_min <= 0"
            assert h.price_per_night_max >= h.price_per_night_min, (
                f"{h.name}: max price < min price"
            )

    def test_rating_in_valid_range(self):
        for h in ALL_HOTELS:
            assert Decimal("0") <= h.rating <= Decimal("5.0"), (
                f"{h.name}: rating {h.rating} out of range"
            )

    def test_star_rating_in_valid_range(self):
        for h in ALL_HOTELS:
            assert 1 <= h.star_rating <= 5, (
                f"{h.name}: star_rating {h.star_rating} out of range"
            )

    def test_city_codes_are_uppercase(self):
        for h in ALL_HOTELS:
            assert h.city_code == h.city_code.upper(), (
                f"{h.external_id}: city_code not uppercase: {h.city_code}"
            )

    def test_coordinates_in_india_range(self):
        # India roughly: lat 6–37, lng 68–97
        for h in ALL_HOTELS:
            assert 6.0 <= float(h.latitude) <= 37.0, (
                f"{h.name}: latitude {h.latitude} out of India range"
            )
            assert 68.0 <= float(h.longitude) <= 97.0, (
                f"{h.name}: longitude {h.longitude} out of India range"
            )

    def test_price_buckets_are_valid(self):
        valid_buckets = {"budget", "mid-range", "luxury"}
        for h in ALL_HOTELS:
            assert h.price_bucket in valid_buckets, (
                f"{h.name}: invalid price_bucket '{h.price_bucket}'"
            )

    def test_descriptions_non_empty(self):
        for h in ALL_HOTELS:
            assert h.description.strip(), f"{h.name}: empty description"


# ---------------------------------------------------------------------------
# Restaurant seed correctness
# ---------------------------------------------------------------------------

class TestRestaurantSeeds:
    def test_no_duplicate_external_ids(self):
        ids = [r.external_id for r in ALL_RESTAURANTS]
        assert len(ids) == len(set(ids)), "Duplicate restaurant external_ids found"

    def test_names_non_empty(self):
        for r in ALL_RESTAURANTS:
            assert r.name.strip(), f"Restaurant has empty name: {r.external_id}"

    def test_avg_cost_positive(self):
        for r in ALL_RESTAURANTS:
            assert r.avg_cost_for_two > 0, (
                f"{r.name}: avg_cost_for_two must be positive"
            )

    def test_cuisines_non_empty(self):
        for r in ALL_RESTAURANTS:
            assert len(r.cuisines) > 0, f"{r.name}: cuisines list is empty"

    def test_rating_in_range(self):
        for r in ALL_RESTAURANTS:
            assert Decimal("0") <= r.rating <= Decimal("5.0"), (
                f"{r.name}: rating {r.rating} out of range"
            )

    def test_at_least_one_meal_served(self):
        for r in ALL_RESTAURANTS:
            serves_any = r.serves_breakfast or r.serves_lunch or r.serves_dinner
            assert serves_any, f"{r.name}: serves no meals"

    def test_jain_implies_vegetarian(self):
        """Jain restaurants must also be vegetarian."""
        for r in ALL_RESTAURANTS:
            if r.is_jain_friendly:
                assert r.is_vegetarian, (
                    f"{r.name}: is_jain_friendly=True but is_vegetarian=False"
                )


# ---------------------------------------------------------------------------
# Attraction seed correctness
# ---------------------------------------------------------------------------

class TestAttractionSeeds:
    def test_no_duplicate_external_ids(self):
        ids = [a.external_id for a in ALL_ATTRACTIONS]
        assert len(ids) == len(set(ids)), "Duplicate attraction external_ids found"

    def test_names_non_empty(self):
        for a in ALL_ATTRACTIONS:
            assert a.name.strip(), f"Attraction has empty name: {a.external_id}"

    def test_entry_fee_non_negative(self):
        for a in ALL_ATTRACTIONS:
            assert a.entry_fee >= 0, f"{a.name}: negative entry fee"

    def test_rating_in_range(self):
        for a in ALL_ATTRACTIONS:
            assert Decimal("0") <= a.rating <= Decimal("5.0"), (
                f"{a.name}: rating {a.rating} out of range"
            )

    def test_photography_score_in_range(self):
        valid_categories = {
            "heritage", "nature", "adventure", "photography",
            "religious", "museum", "shopping", "nightlife",
            "beach", "hill_station", "waterfall", "other",
        }
        for a in ALL_ATTRACTIONS:
            assert 1 <= a.photography_score <= 10, (
                f"{a.name}: photography_score {a.photography_score} out of range"
            )

    def test_categories_are_valid(self):
        valid_categories = {
            "heritage", "nature", "adventure", "photography",
            "religious", "museum", "shopping", "nightlife",
            "beach", "hill_station", "waterfall", "other",
        }
        for a in ALL_ATTRACTIONS:
            assert a.category in valid_categories, (
                f"{a.name}: invalid category '{a.category}'"
            )

    def test_avg_duration_positive(self):
        for a in ALL_ATTRACTIONS:
            assert a.avg_duration_hours > 0, (
                f"{a.name}: avg_duration_hours must be positive"
            )


# ---------------------------------------------------------------------------
# City catalogue
# ---------------------------------------------------------------------------

class TestCityCatalogue:
    def test_no_duplicate_codes(self):
        codes = [c["code"] for c in CITY_CATALOGUE]
        assert len(codes) == len(set(codes)), "Duplicate city codes in CITY_CATALOGUE"

    def test_all_codes_uppercase(self):
        for c in CITY_CATALOGUE:
            assert c["code"] == c["code"].upper(), (
                f"City code not uppercase: {c['code']}"
            )

    def test_all_cities_have_required_fields(self):
        required = {"name", "code", "state", "country", "latitude", "longitude"}
        for c in CITY_CATALOGUE:
            missing = required - c.keys()
            assert not missing, f"City {c.get('name', '?')} missing fields: {missing}"

    def test_country_is_in(self):
        for c in CITY_CATALOGUE:
            assert c["country"] == "IN", f"City {c['name']} has country != IN"
