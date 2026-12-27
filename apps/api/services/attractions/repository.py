"""
AttractionRepository — repository abstraction for attraction discovery.

The repository is responsible for fetching raw AttractionCandidate objects
from a data source. This layer decouples the service from any specific
storage implementation.

Public interface:
  AttractionRepository (ABC)
    search_city(city: str) -> list[AttractionCandidate]

Implementations:
  InMemoryAttractionRepository — in-memory mock data for Jaipur, Goa, Delhi.
    Suitable for development, tests, and Phase 7A (no external APIs yet).

Adding a new city:
  Add entries to _CITY_ATTRACTIONS[city.lower()] in InMemoryAttractionRepository.

Design notes:
  - Repository returns AttractionCandidate (un-scored raw data).
  - Scoring and ranking happen in AttractionDiscoveryService.
  - City lookup is case-insensitive (normalised to lowercase).
  - Unknown cities return an empty list (not an exception).
"""

from __future__ import annotations

import abc
from typing import Sequence

from services.attractions.domain import AttractionCandidate, AttractionCategory


# ---------------------------------------------------------------------------
# Abstract base
# ---------------------------------------------------------------------------

class AttractionRepository(abc.ABC):
    """
    Abstract repository for attraction data.

    Implementations can back this with an in-memory store, a database,
    or an external API — the service layer always sees the same interface.
    """

    @abc.abstractmethod
    def search_city(self, city: str) -> list[AttractionCandidate]:
        """
        Return all AttractionCandidate objects for the given city.

        Args:
            city: Destination city name (case-insensitive).

        Returns:
            List of AttractionCandidate for the city, or [] if unknown.
        """


# ---------------------------------------------------------------------------
# In-memory mock data
# ---------------------------------------------------------------------------

# fmt: off
_JAIPUR: list[dict] = [
    {
        "name": "Amber Fort",
        "city": "Jaipur",
        "category": AttractionCategory.HERITAGE,
        "tags": ["heritage", "history", "fort", "rajput", "scenic", "photography"],
        "rating": 4.6,
        "review_count": 48500,
        "popularity": 0.95,
        "entry_fee": 200.0,
        "avg_duration_hours": 3.0,
        "photography_score": 9,
        "best_time_of_day": "morning",
        "is_must_see": True,
        "description": "Magnificent 16th-century fort with intricate mirrorwork and panoramic views.",
    },
    {
        "name": "City Palace",
        "city": "Jaipur",
        "category": AttractionCategory.HERITAGE,
        "tags": ["heritage", "palace", "museum", "royal", "culture", "history"],
        "rating": 4.5,
        "review_count": 38200,
        "popularity": 0.92,
        "entry_fee": 190.0,
        "avg_duration_hours": 2.5,
        "photography_score": 8,
        "best_time_of_day": "morning",
        "is_must_see": True,
        "description": "Royal palace complex housing museums with arms, costumes, and art.",
    },
    {
        "name": "Hawa Mahal",
        "city": "Jaipur",
        "category": AttractionCategory.HERITAGE,
        "tags": ["heritage", "architecture", "photography", "iconic", "pink city"],
        "rating": 4.5,
        "review_count": 52100,
        "popularity": 0.97,
        "entry_fee": 50.0,
        "avg_duration_hours": 1.0,
        "photography_score": 10,
        "best_time_of_day": "morning",
        "is_must_see": True,
        "description": "Iconic five-storey 'Palace of Winds' with 953 small windows.",
    },
    {
        "name": "Jantar Mantar",
        "city": "Jaipur",
        "category": AttractionCategory.HERITAGE,
        "tags": ["heritage", "science", "astronomy", "history", "UNESCO"],
        "rating": 4.3,
        "review_count": 18900,
        "popularity": 0.78,
        "entry_fee": 70.0,
        "avg_duration_hours": 1.5,
        "photography_score": 7,
        "best_time_of_day": "morning",
        "is_must_see": False,
        "description": "UNESCO-listed astronomical observatory with massive stone instruments.",
    },
    {
        "name": "Nahargarh Fort",
        "city": "Jaipur",
        "category": AttractionCategory.HERITAGE,
        "tags": ["heritage", "fort", "scenic", "viewpoint", "sunset", "photography"],
        "rating": 4.4,
        "review_count": 21700,
        "popularity": 0.82,
        "entry_fee": 50.0,
        "avg_duration_hours": 2.0,
        "photography_score": 9,
        "best_time_of_day": "evening",
        "is_must_see": False,
        "description": "Hilltop fort offering panoramic views of the city; perfect for sunsets.",
    },
    {
        "name": "Jaigarh Fort",
        "city": "Jaipur",
        "category": AttractionCategory.HERITAGE,
        "tags": ["heritage", "fort", "military", "history", "cannon"],
        "rating": 4.3,
        "review_count": 14200,
        "popularity": 0.70,
        "entry_fee": 70.0,
        "avg_duration_hours": 2.0,
        "photography_score": 7,
        "best_time_of_day": "morning",
        "is_must_see": False,
        "description": "Fortress housing the world's largest cannon on wheels.",
    },
    {
        "name": "Jal Mahal",
        "city": "Jaipur",
        "category": AttractionCategory.PHOTOGRAPHY,
        "tags": ["photography", "scenic", "lake", "palace", "architecture"],
        "rating": 4.2,
        "review_count": 28400,
        "popularity": 0.85,
        "entry_fee": 0.0,
        "avg_duration_hours": 0.5,
        "photography_score": 10,
        "best_time_of_day": "evening",
        "is_must_see": False,
        "description": "Floating palace in Man Sagar Lake — iconic for photography from shore.",
    },
    {
        "name": "Birla Mandir",
        "city": "Jaipur",
        "category": AttractionCategory.RELIGIOUS,
        "tags": ["religious", "temple", "spiritual", "architecture", "marble"],
        "rating": 4.5,
        "review_count": 16800,
        "popularity": 0.72,
        "entry_fee": 0.0,
        "avg_duration_hours": 1.0,
        "photography_score": 7,
        "best_time_of_day": "evening",
        "is_must_see": False,
        "description": "Beautiful white marble temple dedicated to Lord Vishnu and Lakshmi.",
    },
    {
        "name": "Johri Bazaar",
        "city": "Jaipur",
        "category": AttractionCategory.SHOPPING,
        "tags": ["shopping", "market", "jewellery", "local", "gems", "culture"],
        "rating": 4.1,
        "review_count": 12500,
        "popularity": 0.68,
        "entry_fee": 0.0,
        "avg_duration_hours": 2.0,
        "photography_score": 6,
        "best_time_of_day": "afternoon",
        "is_must_see": False,
        "description": "Jaipur's famous jewelry market known for gemstones and Kundan work.",
    },
    {
        "name": "Albert Hall Museum",
        "city": "Jaipur",
        "category": AttractionCategory.MUSEUM,
        "tags": ["museum", "history", "art", "culture", "archaeology", "rajasthan"],
        "rating": 4.3,
        "review_count": 11900,
        "popularity": 0.65,
        "entry_fee": 150.0,
        "avg_duration_hours": 2.0,
        "photography_score": 7,
        "best_time_of_day": "morning",
        "is_must_see": False,
        "description": "State museum in a stunning Indo-Saracenic building with rich collections.",
    },
    {
        "name": "Sisodia Rani Garden",
        "city": "Jaipur",
        "category": AttractionCategory.NATURE,
        "tags": ["nature", "garden", "peaceful", "scenic", "picnic"],
        "rating": 4.2,
        "review_count": 8700,
        "popularity": 0.55,
        "entry_fee": 15.0,
        "avg_duration_hours": 1.5,
        "photography_score": 6,
        "best_time_of_day": "morning",
        "is_must_see": False,
        "description": "Terraced garden built for the queen, with fountains and murals.",
    },
    {
        "name": "Chokhi Dhani",
        "city": "Jaipur",
        "category": AttractionCategory.FOOD,
        "tags": ["food", "culture", "rajasthani", "entertainment", "traditional"],
        "rating": 4.4,
        "review_count": 34200,
        "popularity": 0.88,
        "entry_fee": 700.0,
        "avg_duration_hours": 3.0,
        "photography_score": 7,
        "best_time_of_day": "evening",
        "is_must_see": False,
        "description": "Authentic Rajasthani village experience with food, folk performances.",
    },
]

_GOA: list[dict] = [
    {
        "name": "Calangute Beach",
        "city": "Goa",
        "category": AttractionCategory.BEACH,
        "tags": ["beach", "water", "sun", "swimming", "tourist", "popular"],
        "rating": 4.1,
        "review_count": 56800,
        "popularity": 0.95,
        "entry_fee": 0.0,
        "avg_duration_hours": 3.0,
        "photography_score": 8,
        "best_time_of_day": "morning",
        "is_must_see": True,
        "description": "Goa's largest and most popular beach, known for water sports.",
    },
    {
        "name": "Baga Beach",
        "city": "Goa",
        "category": AttractionCategory.BEACH,
        "tags": ["beach", "nightlife", "water sports", "restaurants", "sun"],
        "rating": 4.2,
        "review_count": 48200,
        "popularity": 0.93,
        "entry_fee": 0.0,
        "avg_duration_hours": 4.0,
        "photography_score": 8,
        "best_time_of_day": "afternoon",
        "is_must_see": True,
        "description": "Vibrant beach famous for water sports, shacks, and nightlife.",
    },
    {
        "name": "Dudhsagar Falls",
        "city": "Goa",
        "category": AttractionCategory.WATERFALL,
        "tags": ["waterfall", "nature", "adventure", "trekking", "photography", "scenic"],
        "rating": 4.7,
        "review_count": 31400,
        "popularity": 0.88,
        "entry_fee": 400.0,
        "avg_duration_hours": 5.0,
        "photography_score": 10,
        "best_time_of_day": "morning",
        "is_must_see": True,
        "description": "Majestic four-tiered waterfall surrounded by lush forest.",
    },
    {
        "name": "Basilica of Bom Jesus",
        "city": "Goa",
        "category": AttractionCategory.RELIGIOUS,
        "tags": ["religious", "heritage", "UNESCO", "church", "christian", "history"],
        "rating": 4.6,
        "review_count": 27800,
        "popularity": 0.85,
        "entry_fee": 0.0,
        "avg_duration_hours": 1.5,
        "photography_score": 8,
        "best_time_of_day": "morning",
        "is_must_see": True,
        "description": "UNESCO World Heritage church housing the remains of St. Francis Xavier.",
    },
    {
        "name": "Fort Aguada",
        "city": "Goa",
        "category": AttractionCategory.HERITAGE,
        "tags": ["heritage", "fort", "history", "scenic", "portuguese", "photography"],
        "rating": 4.4,
        "review_count": 22100,
        "popularity": 0.82,
        "entry_fee": 0.0,
        "avg_duration_hours": 1.5,
        "photography_score": 9,
        "best_time_of_day": "morning",
        "is_must_see": False,
        "description": "17th-century Portuguese fort with a lighthouse overlooking the sea.",
    },
    {
        "name": "Anjuna Beach",
        "city": "Goa",
        "category": AttractionCategory.BEACH,
        "tags": ["beach", "hippie", "market", "backpacker", "flea market", "chill"],
        "rating": 4.2,
        "review_count": 35600,
        "popularity": 0.83,
        "entry_fee": 0.0,
        "avg_duration_hours": 3.0,
        "photography_score": 7,
        "best_time_of_day": "afternoon",
        "is_must_see": False,
        "description": "Rocky beach famous for its flea market and bohemian atmosphere.",
    },
    {
        "name": "Palolem Beach",
        "city": "Goa",
        "category": AttractionCategory.BEACH,
        "tags": ["beach", "relaxation", "quiet", "scenic", "swimming", "kayaking"],
        "rating": 4.5,
        "review_count": 29300,
        "popularity": 0.87,
        "entry_fee": 0.0,
        "avg_duration_hours": 4.0,
        "photography_score": 9,
        "best_time_of_day": "morning",
        "is_must_see": False,
        "description": "Crescent-shaped paradise beach in South Goa, calmer and more serene.",
    },
    {
        "name": "Chapora Fort",
        "city": "Goa",
        "category": AttractionCategory.HERITAGE,
        "tags": ["heritage", "fort", "viewpoint", "photography", "scenic", "dil chahta hai"],
        "rating": 4.3,
        "review_count": 18700,
        "popularity": 0.76,
        "entry_fee": 0.0,
        "avg_duration_hours": 1.5,
        "photography_score": 9,
        "best_time_of_day": "evening",
        "is_must_see": False,
        "description": "Ruined fort made famous by Dil Chahta Hai, with stunning views.",
    },
    {
        "name": "Spice Plantation",
        "city": "Goa",
        "category": AttractionCategory.NATURE,
        "tags": ["nature", "spices", "plantation", "guided tour", "outdoor", "organic"],
        "rating": 4.3,
        "review_count": 12800,
        "popularity": 0.65,
        "entry_fee": 800.0,
        "avg_duration_hours": 3.0,
        "photography_score": 7,
        "best_time_of_day": "morning",
        "is_must_see": False,
        "description": "Guided tour of a tropical spice plantation with traditional Goan lunch.",
    },
    {
        "name": "Vagator Beach",
        "city": "Goa",
        "category": AttractionCategory.BEACH,
        "tags": ["beach", "cliffs", "scenic", "photography", "sunset", "rocky"],
        "rating": 4.4,
        "review_count": 21500,
        "popularity": 0.79,
        "entry_fee": 0.0,
        "avg_duration_hours": 2.0,
        "photography_score": 9,
        "best_time_of_day": "evening",
        "is_must_see": False,
        "description": "Dramatic clifftop views and red cliffs meeting the sea.",
    },
    {
        "name": "Goa State Museum",
        "city": "Goa",
        "category": AttractionCategory.MUSEUM,
        "tags": ["museum", "history", "art", "culture", "goan heritage"],
        "rating": 3.9,
        "review_count": 5600,
        "popularity": 0.42,
        "entry_fee": 10.0,
        "avg_duration_hours": 1.5,
        "photography_score": 5,
        "best_time_of_day": "morning",
        "is_must_see": False,
        "description": "Repository of Goan art, sculptures, coins, and Christian art objects.",
    },
    {
        "name": "Curlies Beach Shack",
        "city": "Goa",
        "category": AttractionCategory.NIGHTLIFE,
        "tags": ["nightlife", "food", "beach", "music", "entertainment", "drinks"],
        "rating": 4.0,
        "review_count": 8900,
        "popularity": 0.70,
        "entry_fee": 0.0,
        "avg_duration_hours": 3.0,
        "photography_score": 6,
        "best_time_of_day": "evening",
        "is_must_see": False,
        "description": "Iconic beach shack on Anjuna beach, known for its music and atmosphere.",
    },
]

_DELHI: list[dict] = [
    {
        "name": "Red Fort",
        "city": "Delhi",
        "category": AttractionCategory.HERITAGE,
        "tags": ["heritage", "history", "mughal", "UNESCO", "fort", "monument"],
        "rating": 4.4,
        "review_count": 68200,
        "popularity": 0.97,
        "entry_fee": 50.0,
        "avg_duration_hours": 2.5,
        "photography_score": 9,
        "best_time_of_day": "morning",
        "is_must_see": True,
        "description": "Magnificent red sandstone Mughal fort, India's symbolic Independence site.",
    },
    {
        "name": "Qutub Minar",
        "city": "Delhi",
        "category": AttractionCategory.HERITAGE,
        "tags": ["heritage", "UNESCO", "history", "minaret", "architecture", "photography"],
        "rating": 4.5,
        "review_count": 61800,
        "popularity": 0.96,
        "entry_fee": 40.0,
        "avg_duration_hours": 2.0,
        "photography_score": 9,
        "best_time_of_day": "morning",
        "is_must_see": True,
        "description": "UNESCO-listed 12th-century minaret — tallest brick minaret in the world.",
    },
    {
        "name": "India Gate",
        "city": "Delhi",
        "category": AttractionCategory.HERITAGE,
        "tags": ["heritage", "war memorial", "iconic", "photography", "park", "evening"],
        "rating": 4.5,
        "review_count": 75400,
        "popularity": 0.98,
        "entry_fee": 0.0,
        "avg_duration_hours": 1.5,
        "photography_score": 9,
        "best_time_of_day": "evening",
        "is_must_see": True,
        "description": "War memorial arch dedicated to Indian soldiers; iconic Delhi landmark.",
    },
    {
        "name": "Humayun's Tomb",
        "city": "Delhi",
        "category": AttractionCategory.HERITAGE,
        "tags": ["heritage", "UNESCO", "mughal", "garden", "architecture", "photography"],
        "rating": 4.5,
        "review_count": 32600,
        "popularity": 0.88,
        "entry_fee": 35.0,
        "avg_duration_hours": 2.0,
        "photography_score": 9,
        "best_time_of_day": "morning",
        "is_must_see": True,
        "description": "Stunning Mughal garden tomb, the precursor to the Taj Mahal.",
    },
    {
        "name": "Lotus Temple",
        "city": "Delhi",
        "category": AttractionCategory.RELIGIOUS,
        "tags": ["religious", "spiritual", "architecture", "photography", "peaceful", "bahai"],
        "rating": 4.5,
        "review_count": 41300,
        "popularity": 0.90,
        "entry_fee": 0.0,
        "avg_duration_hours": 1.0,
        "photography_score": 9,
        "best_time_of_day": "afternoon",
        "is_must_see": True,
        "description": "Spectacular lotus-shaped Bahá'í House of Worship open to all faiths.",
    },
    {
        "name": "Akshardham Temple",
        "city": "Delhi",
        "category": AttractionCategory.RELIGIOUS,
        "tags": ["religious", "spiritual", "temple", "architecture", "hinduism", "cultural"],
        "rating": 4.7,
        "review_count": 54700,
        "popularity": 0.94,
        "entry_fee": 0.0,
        "avg_duration_hours": 3.5,
        "photography_score": 8,
        "best_time_of_day": "afternoon",
        "is_must_see": True,
        "description": "Grand Hindu temple complex with exhibitions, boat rides, and light show.",
    },
    {
        "name": "Chandni Chowk",
        "city": "Delhi",
        "category": AttractionCategory.SHOPPING,
        "tags": ["shopping", "market", "food", "street food", "old delhi", "local", "chaos"],
        "rating": 4.2,
        "review_count": 47800,
        "popularity": 0.92,
        "entry_fee": 0.0,
        "avg_duration_hours": 3.0,
        "photography_score": 8,
        "best_time_of_day": "morning",
        "is_must_see": True,
        "description": "Old Delhi's labyrinthine market—street food, wholesale shops, and chaos.",
    },
    {
        "name": "National Museum",
        "city": "Delhi",
        "category": AttractionCategory.MUSEUM,
        "tags": ["museum", "history", "art", "archaeology", "culture", "national"],
        "rating": 4.2,
        "review_count": 19400,
        "popularity": 0.72,
        "entry_fee": 20.0,
        "avg_duration_hours": 3.0,
        "photography_score": 6,
        "best_time_of_day": "morning",
        "is_must_see": False,
        "description": "Largest museum in India with over 200,000 artifacts spanning 5,000 years.",
    },
    {
        "name": "Lodi Garden",
        "city": "Delhi",
        "category": AttractionCategory.NATURE,
        "tags": ["nature", "park", "heritage", "tombs", "peaceful", "morning walk", "green"],
        "rating": 4.5,
        "review_count": 28900,
        "popularity": 0.80,
        "entry_fee": 0.0,
        "avg_duration_hours": 2.0,
        "photography_score": 8,
        "best_time_of_day": "morning",
        "is_must_see": False,
        "description": "Serene garden with 15th-century Lodi Dynasty tombs — a green oasis.",
    },
    {
        "name": "Dilli Haat",
        "city": "Delhi",
        "category": AttractionCategory.SHOPPING,
        "tags": ["shopping", "craft", "culture", "food", "handicrafts", "regional"],
        "rating": 4.1,
        "review_count": 22700,
        "popularity": 0.75,
        "entry_fee": 100.0,
        "avg_duration_hours": 2.5,
        "photography_score": 7,
        "best_time_of_day": "afternoon",
        "is_must_see": False,
        "description": "Curated craft bazaar showcasing handicrafts and cuisines from all states.",
    },
    {
        "name": "Hauz Khas Village",
        "city": "Delhi",
        "category": AttractionCategory.NIGHTLIFE,
        "tags": ["nightlife", "heritage", "food", "art", "cafes", "lake", "young"],
        "rating": 4.2,
        "review_count": 31500,
        "popularity": 0.82,
        "entry_fee": 0.0,
        "avg_duration_hours": 3.0,
        "photography_score": 8,
        "best_time_of_day": "evening",
        "is_must_see": False,
        "description": "Trendy village with medieval ruins, boutiques, cafes, and art galleries.",
    },
    {
        "name": "Jama Masjid",
        "city": "Delhi",
        "category": AttractionCategory.RELIGIOUS,
        "tags": ["religious", "mosque", "mughal", "heritage", "old delhi", "photography"],
        "rating": 4.4,
        "review_count": 39600,
        "popularity": 0.89,
        "entry_fee": 0.0,
        "avg_duration_hours": 1.0,
        "photography_score": 9,
        "best_time_of_day": "morning",
        "is_must_see": False,
        "description": "India's largest mosque, built by Shah Jahan, with iconic domes and minarets.",
    },
    {
        "name": "Rashtrapati Bhavan",
        "city": "Delhi",
        "category": AttractionCategory.HERITAGE,
        "tags": ["heritage", "presidential", "architecture", "garden", "government"],
        "rating": 4.5,
        "review_count": 24100,
        "popularity": 0.79,
        "entry_fee": 0.0,
        "avg_duration_hours": 2.0,
        "photography_score": 8,
        "best_time_of_day": "morning",
        "is_must_see": False,
        "description": "India's presidential residence — Mughal Gardens open seasonally.",
    },
]
# fmt: on

# Master lookup: city (lowercase) → list of raw dicts
_CITY_ATTRACTIONS: dict[str, list[dict]] = {
    "jaipur": _JAIPUR,
    "goa":    _GOA,
    "delhi":  _DELHI,
}


# ---------------------------------------------------------------------------
# In-memory implementation
# ---------------------------------------------------------------------------

class InMemoryAttractionRepository(AttractionRepository):
    """
    In-memory repository backed by hard-coded mock data.

    Suitable for Phase 7A (no external APIs). Returns AttractionCandidate
    objects built from the static _CITY_ATTRACTIONS lookup.

    City lookup is case-insensitive. Unknown cities return [].

    Supported cities:
      - Jaipur  (12 attractions)
      - Goa     (12 attractions)
      - Delhi   (13 attractions)
    """

    def search_city(self, city: str) -> list[AttractionCandidate]:
        """
        Return AttractionCandidate list for the given city.

        Args:
            city: Destination city name (case-insensitive).

        Returns:
            List of AttractionCandidate, or [] if city is not in the catalogue.
        """
        raw_list = _CITY_ATTRACTIONS.get(city.strip().lower(), [])
        return [AttractionCandidate(**item) for item in raw_list]

    @property
    def supported_cities(self) -> list[str]:
        """List of supported city names (title-cased for display)."""
        return [c.title() for c in _CITY_ATTRACTIONS]
