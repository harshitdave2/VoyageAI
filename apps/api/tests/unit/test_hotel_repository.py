"""
Unit tests for InMemoryHotelRepository — Phase 7B.

Covers:
  - search_city() for all supported cities
  - Case-insensitive lookup
  - Unknown city returns []
  - All candidates are valid HotelCandidate instances
  - Data integrity: ratings, prices, popularity in bounds
  - Supported cities list
  - Per-city minimum counts
"""

from __future__ import annotations

import pytest

from services.hotels.domain import HotelCandidate, HotelStyle
from services.hotels.repository import InMemoryHotelRepository


@pytest.fixture
def repo() -> InMemoryHotelRepository:
    return InMemoryHotelRepository()


class TestSupportedCities:
    def test_supported_cities_includes_jaipur(self, repo):
        cities = [c.lower() for c in repo.supported_cities]
        assert "jaipur" in cities

    def test_supported_cities_includes_delhi(self, repo):
        cities = [c.lower() for c in repo.supported_cities]
        assert "delhi" in cities

    def test_supported_cities_includes_mumbai(self, repo):
        cities = [c.lower() for c in repo.supported_cities]
        assert "mumbai" in cities

    def test_supported_cities_includes_goa(self, repo):
        cities = [c.lower() for c in repo.supported_cities]
        assert "goa" in cities

    def test_supported_cities_includes_mussoorie(self, repo):
        cities = [c.lower() for c in repo.supported_cities]
        assert "mussoorie" in cities

    def test_supported_cities_returns_list(self, repo):
        assert isinstance(repo.supported_cities, list)

    def test_supported_cities_all_strings(self, repo):
        for city in repo.supported_cities:
            assert isinstance(city, str)


class TestSearchCity:
    @pytest.mark.parametrize("city", ["Jaipur", "Delhi", "Mumbai", "Goa", "Mussoorie"])
    def test_known_city_returns_results(self, repo, city):
        results = repo.search_city(city)
        assert len(results) > 0

    @pytest.mark.parametrize("city", ["jaipur", "JAIPUR", "Jaipur", "jAiPuR"])
    def test_jaipur_case_insensitive(self, repo, city):
        results = repo.search_city(city)
        assert len(results) > 0

    @pytest.mark.parametrize("city", ["goa", "GOA", "Goa"])
    def test_goa_case_insensitive(self, repo, city):
        results = repo.search_city(city)
        assert len(results) > 0

    @pytest.mark.parametrize("city", ["delhi", "DELHI", "Delhi"])
    def test_delhi_case_insensitive(self, repo, city):
        results = repo.search_city(city)
        assert len(results) > 0

    def test_unknown_city_returns_empty(self, repo):
        assert repo.search_city("Atlantis") == []

    def test_empty_string_returns_empty(self, repo):
        assert repo.search_city("") == []

    def test_whitespace_city_returns_empty(self, repo):
        assert repo.search_city("   ") == []

    @pytest.mark.parametrize("city", ["Jaipur", "Delhi", "Mumbai", "Goa", "Mussoorie"])
    def test_returns_hotel_candidates(self, repo, city):
        results = repo.search_city(city)
        for item in results:
            assert isinstance(item, HotelCandidate)


class TestDataIntegrity:
    @pytest.mark.parametrize("city", ["Jaipur", "Delhi", "Mumbai", "Goa", "Mussoorie"])
    def test_all_ratings_in_range(self, repo, city):
        for h in repo.search_city(city):
            if h.rating is not None:
                assert 0.0 <= h.rating <= 5.0

    @pytest.mark.parametrize("city", ["Jaipur", "Delhi", "Mumbai", "Goa", "Mussoorie"])
    def test_all_popularity_in_range(self, repo, city):
        for h in repo.search_city(city):
            assert 0.0 <= h.popularity_score <= 1.0

    @pytest.mark.parametrize("city", ["Jaipur", "Delhi", "Mumbai", "Goa", "Mussoorie"])
    def test_all_prices_non_negative(self, repo, city):
        for h in repo.search_city(city):
            assert h.average_price_per_night >= 0.0

    @pytest.mark.parametrize("city", ["Jaipur", "Delhi", "Mumbai", "Goa", "Mussoorie"])
    def test_all_styles_valid(self, repo, city):
        for h in repo.search_city(city):
            assert isinstance(h.style, HotelStyle)

    @pytest.mark.parametrize("city", ["Jaipur", "Delhi", "Mumbai", "Goa", "Mussoorie"])
    def test_all_amenities_frozenset(self, repo, city):
        for h in repo.search_city(city):
            assert isinstance(h.amenities, frozenset)

    @pytest.mark.parametrize("city", ["Jaipur", "Delhi", "Mumbai", "Goa", "Mussoorie"])
    def test_all_names_non_empty(self, repo, city):
        for h in repo.search_city(city):
            assert len(h.name.strip()) > 0

    def test_jaipur_has_at_least_5_hotels(self, repo):
        assert len(repo.search_city("Jaipur")) >= 5

    def test_delhi_has_at_least_5_hotels(self, repo):
        assert len(repo.search_city("Delhi")) >= 5

    def test_mumbai_has_at_least_5_hotels(self, repo):
        assert len(repo.search_city("Mumbai")) >= 5

    def test_goa_has_at_least_5_hotels(self, repo):
        assert len(repo.search_city("Goa")) >= 5

    def test_mussoorie_has_at_least_5_hotels(self, repo):
        assert len(repo.search_city("Mussoorie")) >= 5


class TestStyleCoverage:
    def test_jaipur_has_hostel(self, repo):
        styles = {h.style for h in repo.search_city("Jaipur")}
        assert HotelStyle.HOSTEL in styles

    def test_jaipur_has_luxury(self, repo):
        styles = {h.style for h in repo.search_city("Jaipur")}
        assert HotelStyle.LUXURY in styles

    def test_jaipur_has_mid_range(self, repo):
        styles = {h.style for h in repo.search_city("Jaipur")}
        assert HotelStyle.MID_RANGE in styles

    def test_delhi_has_multiple_styles(self, repo):
        styles = {h.style for h in repo.search_city("Delhi")}
        assert len(styles) >= 3

    def test_goa_covers_hostel_to_luxury(self, repo):
        styles = {h.style for h in repo.search_city("Goa")}
        assert HotelStyle.HOSTEL in styles or HotelStyle.BUDGET in styles
        assert HotelStyle.LUXURY in styles


class TestPriceVariation:
    def test_jaipur_has_budget_and_luxury_price_range(self, repo):
        prices = [h.average_price_per_night for h in repo.search_city("Jaipur")]
        assert min(prices) < 2000
        assert max(prices) > 10000

    def test_delhi_has_wide_price_range(self, repo):
        prices = [h.average_price_per_night for h in repo.search_city("Delhi")]
        assert max(prices) > min(prices)

    def test_mumbai_has_luxury_price(self, repo):
        prices = [h.average_price_per_night for h in repo.search_city("Mumbai")]
        assert max(prices) >= 10000
