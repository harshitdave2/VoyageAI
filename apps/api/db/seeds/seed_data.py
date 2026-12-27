"""
Seed data for the AI Travel Planning Platform catalogue.

Cities covered: Goa, Jaipur, Mumbai, Delhi, Munnar (Kerala)
Data source: "seed" (internal curated dataset, not from any live API)

All external_ids use a deterministic slug pattern:
  {entity_type}_{city_code}_{sequence}
  e.g., hotel_GOA_001

This allows safe re-runs (upsert on external_id where source='seed').

Data accuracy: representative/synthetic for development and testing.
Production data should come from provider APIs (Phase 5+).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional


# ---------------------------------------------------------------------------
# Data contracts (typed seed records)
# ---------------------------------------------------------------------------

@dataclass
class HotelSeed:
    external_id: str
    name: str
    city: str
    city_code: str
    state: str
    star_rating: int
    price_bucket: str
    price_per_night_min: Decimal
    price_per_night_max: Decimal
    rating: Decimal
    review_count: int
    description: str
    latitude: Decimal
    longitude: Decimal
    address: str
    has_wifi: bool = True
    has_ac: bool = True
    has_pool: bool = False
    has_gym: bool = False
    has_restaurant: bool = False
    has_parking: bool = True
    is_pet_friendly: bool = False
    serves_vegetarian: bool = True
    chain_name: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    attributes: dict = field(default_factory=dict)


@dataclass
class RestaurantSeed:
    external_id: str
    name: str
    city: str
    city_code: str
    state: str
    price_bucket: str
    avg_cost_for_two: Decimal
    rating: Decimal
    review_count: int
    cuisines: list[str]
    description: str
    latitude: Decimal
    longitude: Decimal
    address: str
    is_vegetarian: bool = False
    is_vegan_friendly: bool = False
    is_jain_friendly: bool = False
    is_halal: bool = False
    is_gluten_free: bool = False
    serves_breakfast: bool = False
    serves_lunch: bool = True
    serves_dinner: bool = True
    is_open_sundays: bool = True
    tags: list[str] = field(default_factory=list)
    attributes: dict = field(default_factory=dict)


@dataclass
class AttractionSeed:
    external_id: str
    name: str
    city: str
    city_code: str
    state: str
    category: str
    entry_fee: Decimal
    rating: Decimal
    review_count: int
    avg_duration_hours: Decimal
    description: str
    latitude: Decimal
    longitude: Decimal
    photography_score: int
    best_time_of_day: str
    best_season: str
    is_wheelchair_accessible: bool = False
    requires_booking: bool = False
    tags: list[str] = field(default_factory=list)
    attributes: dict = field(default_factory=dict)
    opening_hours: Optional[str] = None


# ---------------------------------------------------------------------------
# GOA
# ---------------------------------------------------------------------------

GOA_HOTELS: list[HotelSeed] = [
    HotelSeed(
        external_id="hotel_GOA_001",
        name="Treehouse Boutique Resort",
        city="Goa", city_code="GOA", state="Goa",
        star_rating=3, price_bucket="budget",
        price_per_night_min=Decimal("1800"), price_per_night_max=Decimal("2800"),
        rating=Decimal("4.1"), review_count=312,
        latitude=Decimal("15.5129"), longitude=Decimal("73.8378"),
        address="Calangute Beach Road, North Goa",
        has_pool=True, has_restaurant=True, serves_vegetarian=True,
        description="Cosy eco-resort near Calangute Beach. Known for its garden cottages and proximity to flea markets.",
        tags=["beach", "budget", "eco", "nature", "calangute"],
        attributes={"check_in_time": "14:00", "check_out_time": "12:00"},
    ),
    HotelSeed(
        external_id="hotel_GOA_002",
        name="The Postcard Cuelim",
        city="Goa", city_code="GOA", state="Goa",
        star_rating=4, price_bucket="mid-range",
        price_per_night_min=Decimal("4500"), price_per_night_max=Decimal("7500"),
        rating=Decimal("4.5"), review_count=489,
        latitude=Decimal("15.1780"), longitude=Decimal("73.9564"),
        address="Cuelim, South Goa",
        has_pool=True, has_gym=True, has_restaurant=True, serves_vegetarian=True,
        chain_name="The Postcard Hotels",
        description="Heritage property with Portuguese-Goan architecture, infinity pool, and Ayurvedic spa in South Goa.",
        tags=["heritage", "luxury", "spa", "pool", "south goa", "photography"],
        attributes={"check_in_time": "15:00", "spa": True, "heritage_property": True},
    ),
    HotelSeed(
        external_id="hotel_GOA_003",
        name="Alila Diwa Goa",
        city="Goa", city_code="GOA", state="Goa",
        star_rating=5, price_bucket="luxury",
        price_per_night_min=Decimal("12000"), price_per_night_max=Decimal("25000"),
        rating=Decimal("4.7"), review_count=1823,
        latitude=Decimal("15.2654"), longitude=Decimal("73.9520"),
        address="Adao Waddo, Majorda, South Goa",
        has_pool=True, has_gym=True, has_restaurant=True,
        chain_name="Alila Hotels",
        serves_vegetarian=True,
        description="Award-winning luxury resort with paddy field views, multiple restaurants, and Spa Alila.",
        tags=["luxury", "spa", "pool", "fine dining", "photography", "south goa"],
        attributes={"pool_count": 2, "beach_access": True, "check_in_time": "14:00"},
    ),
    HotelSeed(
        external_id="hotel_GOA_004",
        name="GoStops Goa Hostel",
        city="Goa", city_code="GOA", state="Goa",
        star_rating=2, price_bucket="budget",
        price_per_night_min=Decimal("600"), price_per_night_max=Decimal("1400"),
        rating=Decimal("4.0"), review_count=734,
        latitude=Decimal("15.5543"), longitude=Decimal("73.7749"),
        address="Mapusa Road, Anjuna, North Goa",
        has_pool=False, has_restaurant=True, serves_vegetarian=True,
        description="Popular backpacker hostel in Anjuna. Social atmosphere, rooftop bar, and walking distance to flea market.",
        tags=["budget", "hostel", "backpacker", "anjuna", "social"],
        attributes={"dorm_available": True, "rooftop_bar": True},
    ),
]

GOA_RESTAURANTS: list[RestaurantSeed] = [
    RestaurantSeed(
        external_id="rest_GOA_001",
        name="Fisherman's Wharf",
        city="Goa", city_code="GOA", state="Goa",
        price_bucket="mid-range", avg_cost_for_two=Decimal("900"),
        rating=Decimal("4.3"), review_count=2847,
        cuisines=["Goan", "Seafood", "Indian"],
        latitude=Decimal("15.4909"), longitude=Decimal("73.8278"),
        address="Cavelossim Beach, South Goa",
        serves_breakfast=False, serves_lunch=True, serves_dinner=True,
        description="Iconic waterfront restaurant serving authentic Goan fish curry, prawn masala, and lobster.",
        tags=["seafood", "goan", "waterfront", "local favourite"],
        attributes={"famous_dish": "Prawn Balchão", "outdoor_seating": True},
    ),
    RestaurantSeed(
        external_id="rest_GOA_002",
        name="Gunpowder",
        city="Goa", city_code="GOA", state="Goa",
        price_bucket="mid-range", avg_cost_for_two=Decimal("700"),
        rating=Decimal("4.4"), review_count=1203,
        cuisines=["South Indian", "Coastal", "Kerala"],
        latitude=Decimal("15.5497"), longitude=Decimal("73.7638"),
        address="House 62, Assagao, North Goa",
        is_vegetarian=False, serves_breakfast=False, serves_lunch=True, serves_dinner=True,
        description="Charming heritage house restaurant famous for Keralan and coastal Indian food. Known for their appam and stew.",
        tags=["south indian", "heritage", "garden seating", "assagao"],
        attributes={"famous_dish": "Appam with Stew", "garden_seating": True},
    ),
    RestaurantSeed(
        external_id="rest_GOA_003",
        name="Café de Arte",
        city="Goa", city_code="GOA", state="Goa",
        price_bucket="budget", avg_cost_for_two=Decimal("400"),
        rating=Decimal("4.2"), review_count=587,
        cuisines=["Cafe", "Continental", "Indian", "Goan"],
        latitude=Decimal("15.5016"), longitude=Decimal("73.8321"),
        address="MG Road, Panaji, Goa",
        is_vegetarian=False, serves_breakfast=True, serves_lunch=True, serves_dinner=True,
        description="Quaint art café in Panaji serving all-day breakfast, pancakes, and local Goan snacks.",
        tags=["cafe", "breakfast", "art", "panaji", "local"],
        attributes={"famous_dish": "Goan Chorizo Omelette", "wifi": True},
    ),
    RestaurantSeed(
        external_id="rest_GOA_004",
        name="Thalassa",
        city="Goa", city_code="GOA", state="Goa",
        price_bucket="luxury", avg_cost_for_two=Decimal("2200"),
        rating=Decimal("4.5"), review_count=3102,
        cuisines=["Greek", "Mediterranean", "Seafood"],
        latitude=Decimal("15.6011"), longitude=Decimal("73.7065"),
        address="Small Vagator Beach, Vagator, North Goa",
        is_vegetarian=False, serves_breakfast=False, serves_lunch=True, serves_dinner=True,
        description="Clifftop Greek restaurant with stunning sunset views over Vagator. Known for mezze platters and fresh seafood.",
        tags=["sunset views", "greek", "mediterranean", "romantic", "vagator"],
        attributes={"famous_dish": "Prawn Saganaki", "outdoor_seating": True, "sunset_views": True},
    ),
    RestaurantSeed(
        external_id="rest_GOA_005",
        name="Bhojan Shala",
        city="Goa", city_code="GOA", state="Goa",
        price_bucket="budget", avg_cost_for_two=Decimal("300"),
        rating=Decimal("4.1"), review_count=412,
        cuisines=["North Indian", "Gujarati", "Thali"],
        latitude=Decimal("15.4959"), longitude=Decimal("73.8271"),
        address="Dr. Dada Vaidya Road, Panaji",
        is_vegetarian=True, is_jain_friendly=True, serves_breakfast=True, serves_lunch=True, serves_dinner=True,
        description="Pure vegetarian restaurant serving unlimited thali meals with Gujarati and North Indian dishes.",
        tags=["vegetarian", "thali", "jain friendly", "budget", "unlimited"],
        attributes={"thali_available": True, "famous_dish": "Gujarati Thali"},
    ),
]

GOA_ATTRACTIONS: list[AttractionSeed] = [
    AttractionSeed(
        external_id="attr_GOA_001",
        name="Dudhsagar Waterfalls",
        city="Goa", city_code="GOA", state="Goa",
        category="waterfall",
        entry_fee=Decimal("400"), rating=Decimal("4.5"), review_count=8934,
        avg_duration_hours=Decimal("4.0"),
        latitude=Decimal("15.3144"), longitude=Decimal("74.3142"),
        photography_score=9, best_time_of_day="morning", best_season="monsoon",
        description="One of India's tallest waterfalls at 310m, surrounded by dense forest in Bhagwan Mahavir Wildlife Sanctuary.",
        tags=["waterfall", "nature", "photography", "adventure", "trekking", "wildlife"],
        attributes={"height_meters": 310, "jeep_safari_required": True},
        opening_hours="7:00 AM - 4:00 PM",
        requires_booking=True,
    ),
    AttractionSeed(
        external_id="attr_GOA_002",
        name="Fort Aguada",
        city="Goa", city_code="GOA", state="Goa",
        category="heritage",
        entry_fee=Decimal("0"), rating=Decimal("4.3"), review_count=12450,
        avg_duration_hours=Decimal("1.5"),
        latitude=Decimal("15.4945"), longitude=Decimal("73.7748"),
        photography_score=8, best_time_of_day="evening", best_season="winter",
        description="17th-century Portuguese fort with a lighthouse offering panoramic views of the Arabian Sea and Mandovi River.",
        tags=["heritage", "fort", "photography", "views", "history", "portuguese"],
        attributes={"year_built": 1612, "lighthouse": True},
        opening_hours="9:30 AM - 5:00 PM",
        is_wheelchair_accessible=True,
    ),
    AttractionSeed(
        external_id="attr_GOA_003",
        name="Anjuna Flea Market",
        city="Goa", city_code="GOA", state="Goa",
        category="shopping",
        entry_fee=Decimal("0"), rating=Decimal("4.0"), review_count=6723,
        avg_duration_hours=Decimal("2.5"),
        latitude=Decimal("15.5715"), longitude=Decimal("73.7423"),
        photography_score=7, best_time_of_day="morning", best_season="winter",
        description="Iconic Wednesday flea market. Antiques, handicrafts, clothes, spices, and live music.",
        tags=["shopping", "market", "culture", "local", "flea market", "photography"],
        attributes={"day_of_week": "Wednesday", "cash_preferred": True},
        opening_hours="Wednesday 8:00 AM - 6:00 PM",
    ),
    AttractionSeed(
        external_id="attr_GOA_004",
        name="Basilica of Bom Jesus",
        city="Goa", city_code="GOA", state="Goa",
        category="religious",
        entry_fee=Decimal("0"), rating=Decimal("4.6"), review_count=18932,
        avg_duration_hours=Decimal("1.0"),
        latitude=Decimal("15.5009"), longitude=Decimal("73.9117"),
        photography_score=8, best_time_of_day="morning", best_season="winter",
        description="UNESCO World Heritage Site. 16th-century Baroque church housing the remains of St. Francis Xavier.",
        tags=["religious", "heritage", "unesco", "church", "history", "photography"],
        attributes={"unesco_heritage": True, "year_built": 1605},
        is_wheelchair_accessible=True,
        opening_hours="9:00 AM - 6:30 PM",
    ),
    AttractionSeed(
        external_id="attr_GOA_005",
        name="Palolem Beach",
        city="Goa", city_code="GOA", state="Goa",
        category="beach",
        entry_fee=Decimal("0"), rating=Decimal("4.4"), review_count=15247,
        avg_duration_hours=Decimal("3.0"),
        latitude=Decimal("15.0121"), longitude=Decimal("74.0232"),
        photography_score=9, best_time_of_day="evening", best_season="winter",
        description="Crescent-shaped beach in South Goa with calm waters, beach shacks, and kayaking opportunities.",
        tags=["beach", "water", "photography", "swimming", "kayaking", "south goa"],
        attributes={"water_sports": True, "beach_shacks": True},
    ),
]


# ---------------------------------------------------------------------------
# JAIPUR
# ---------------------------------------------------------------------------

JAIPUR_HOTELS: list[HotelSeed] = [
    HotelSeed(
        external_id="hotel_JAI_001",
        name="Zostel Jaipur",
        city="Jaipur", city_code="JAI", state="Rajasthan",
        star_rating=2, price_bucket="budget",
        price_per_night_min=Decimal("500"), price_per_night_max=Decimal("1200"),
        rating=Decimal("4.3"), review_count=1892,
        latitude=Decimal("26.9218"), longitude=Decimal("75.8272"),
        address="Near Hawa Mahal, Old City, Jaipur",
        has_restaurant=True, serves_vegetarian=True,
        description="Highly rated hostel in the old city heart, walking distance to Hawa Mahal and local bazaars.",
        tags=["budget", "hostel", "old city", "heritage", "backpacker"],
        attributes={"dorm_available": True, "rooftop_view": True},
    ),
    HotelSeed(
        external_id="hotel_JAI_002",
        name="Alsisar Haveli",
        city="Jaipur", city_code="JAI", state="Rajasthan",
        star_rating=4, price_bucket="mid-range",
        price_per_night_min=Decimal("3200"), price_per_night_max=Decimal("5800"),
        rating=Decimal("4.5"), review_count=728,
        latitude=Decimal("26.9229"), longitude=Decimal("75.8156"),
        address="Sansar Chandra Road, Jaipur",
        has_pool=True, has_restaurant=True, serves_vegetarian=True,
        description="200-year-old restored haveli with ornate frescoes, courtyard pool, and traditional Rajasthani hospitality.",
        tags=["heritage", "haveli", "rajasthani", "photography", "pool"],
        attributes={"heritage_property": True, "year_built": 1892, "fresco_art": True},
    ),
    HotelSeed(
        external_id="hotel_JAI_003",
        name="Rambagh Palace",
        city="Jaipur", city_code="JAI", state="Rajasthan",
        star_rating=5, price_bucket="luxury",
        price_per_night_min=Decimal("25000"), price_per_night_max=Decimal("80000"),
        rating=Decimal("4.8"), review_count=3421,
        latitude=Decimal("26.8960"), longitude=Decimal("75.8116"),
        address="Bhawani Singh Road, Jaipur",
        has_pool=True, has_gym=True, has_restaurant=True,
        chain_name="Taj Hotels",
        serves_vegetarian=True,
        description="Former residence of Maharaja of Jaipur, now a palace hotel. Gardens, polo grounds, and Suvarna Mahal restaurant.",
        tags=["luxury", "palace", "heritage", "photography", "royalty", "taj"],
        attributes={"palace_hotel": True, "polo_grounds": True, "spa": True},
    ),
    HotelSeed(
        external_id="hotel_JAI_004",
        name="Pearl Palace Heritage",
        city="Jaipur", city_code="JAI", state="Rajasthan",
        star_rating=3, price_bucket="mid-range",
        price_per_night_min=Decimal("2000"), price_per_night_max=Decimal("3500"),
        rating=Decimal("4.6"), review_count=2140,
        latitude=Decimal("26.9201"), longitude=Decimal("75.8198"),
        address="Hathroi Fort, Hari Kishan Somani Marg, Jaipur",
        has_restaurant=True, serves_vegetarian=True,
        description="Award-winning budget-friendly boutique hotel with rooftop restaurant and stunning views of Amer Fort.",
        tags=["boutique", "heritage", "rooftop", "value for money", "views"],
        attributes={"rooftop_restaurant": True, "award_winning": True},
    ),
]

JAIPUR_RESTAURANTS: list[RestaurantSeed] = [
    RestaurantSeed(
        external_id="rest_JAI_001",
        name="Suvarna Mahal",
        city="Jaipur", city_code="JAI", state="Rajasthan",
        price_bucket="luxury", avg_cost_for_two=Decimal("4000"),
        rating=Decimal("4.6"), review_count=891,
        cuisines=["Rajasthani", "Indian", "North Indian"],
        latitude=Decimal("26.8960"), longitude=Decimal("75.8116"),
        address="Rambagh Palace, Bhawani Singh Road",
        is_vegetarian=False, serves_breakfast=True, serves_lunch=True, serves_dinner=True,
        description="Fine dining inside Rambagh Palace. Royal Rajasthani thali and live classical music. A truly regal experience.",
        tags=["fine dining", "rajasthani", "palace", "royal", "live music"],
        attributes={"dress_code": "Smart Casual", "famous_dish": "Lal Maas"},
    ),
    RestaurantSeed(
        external_id="rest_JAI_002",
        name="Lakshmi Mishthan Bhandar (LMB)",
        city="Jaipur", city_code="JAI", state="Rajasthan",
        price_bucket="budget", avg_cost_for_two=Decimal("400"),
        rating=Decimal("4.3"), review_count=5678,
        cuisines=["Rajasthani", "Indian", "Sweets", "Thali"],
        latitude=Decimal("26.9204"), longitude=Decimal("75.8253"),
        address="Johari Bazaar, Jaipur",
        is_vegetarian=True, is_jain_friendly=True,
        serves_breakfast=True, serves_lunch=True, serves_dinner=True,
        description="Legendary vegetarian restaurant and sweet shop since 1954. Famous for Dal Baati Churma and Ghewar.",
        tags=["vegetarian", "thali", "sweets", "jain friendly", "traditional", "budget"],
        attributes={"famous_dish": "Dal Baati Churma", "since_year": 1954},
    ),
    RestaurantSeed(
        external_id="rest_JAI_003",
        name="Natraj Restaurant",
        city="Jaipur", city_code="JAI", state="Rajasthan",
        price_bucket="budget", avg_cost_for_two=Decimal("300"),
        rating=Decimal("4.2"), review_count=3241,
        cuisines=["Rajasthani", "Indian", "Thali"],
        latitude=Decimal("26.9102"), longitude=Decimal("75.8201"),
        address="MI Road, Jaipur",
        is_vegetarian=True,
        serves_breakfast=False, serves_lunch=True, serves_dinner=True,
        description="Popular vegetarian restaurant on MI Road serving unlimited Rajasthani thali. Excellent value.",
        tags=["vegetarian", "thali", "rajasthani", "budget", "unlimited"],
        attributes={"famous_dish": "Rajasthani Thali"},
    ),
    RestaurantSeed(
        external_id="rest_JAI_004",
        name="Tapri Central",
        city="Jaipur", city_code="JAI", state="Rajasthan",
        price_bucket="budget", avg_cost_for_two=Decimal("350"),
        rating=Decimal("4.4"), review_count=4120,
        cuisines=["Cafe", "Indian", "Continental", "Beverages"],
        latitude=Decimal("26.9012"), longitude=Decimal("75.8356"),
        address="1, Sawai Jai Singh Highway, Near PVR",
        is_vegetarian=False,
        serves_breakfast=True, serves_lunch=True, serves_dinner=True,
        description="Hip rooftop café known for masala chai, sandwiches, and views of Nahargarh Fort. Popular with travellers.",
        tags=["cafe", "chai", "rooftop", "views", "instagram", "photography"],
        attributes={"famous_dish": "Masala Chai", "rooftop": True},
    ),
    RestaurantSeed(
        external_id="rest_JAI_005",
        name="Handi Restaurant",
        city="Jaipur", city_code="JAI", state="Rajasthan",
        price_bucket="mid-range", avg_cost_for_two=Decimal("800"),
        rating=Decimal("4.3"), review_count=2893,
        cuisines=["North Indian", "Mughlai", "Rajasthani"],
        latitude=Decimal("26.9179"), longitude=Decimal("75.8124"),
        address="MI Road, Jaipur",
        serves_breakfast=False, serves_lunch=True, serves_dinner=True,
        is_halal=True,
        description="Classic North Indian and Mughlai cuisine. Their Butter Chicken and Seekh Kebab are city favourites.",
        tags=["north indian", "mughlai", "kebab", "halal", "dinner"],
        attributes={"famous_dish": "Laal Maas", "open_air_section": True},
    ),
]

JAIPUR_ATTRACTIONS: list[AttractionSeed] = [
    AttractionSeed(
        external_id="attr_JAI_001",
        name="Amer Fort",
        city="Jaipur", city_code="JAI", state="Rajasthan",
        category="heritage",
        entry_fee=Decimal("200"), rating=Decimal("4.6"), review_count=35821,
        avg_duration_hours=Decimal("3.0"),
        latitude=Decimal("26.9855"), longitude=Decimal("75.8513"),
        photography_score=10, best_time_of_day="morning", best_season="winter",
        description="Majestic 16th-century Rajput fort with intricate mirror work, Sheesh Mahal, and elephant safaris.",
        tags=["heritage", "fort", "rajputana", "photography", "history", "rajasthan"],
        attributes={"elephant_safari": True, "light_and_sound_show": True},
        opening_hours="8:00 AM - 5:30 PM",
        requires_booking=True,
        is_wheelchair_accessible=False,
    ),
    AttractionSeed(
        external_id="attr_JAI_002",
        name="Hawa Mahal",
        city="Jaipur", city_code="JAI", state="Rajasthan",
        category="heritage",
        entry_fee=Decimal("50"), rating=Decimal("4.4"), review_count=28450,
        avg_duration_hours=Decimal("1.0"),
        latitude=Decimal("26.9239"), longitude=Decimal("75.8267"),
        photography_score=9, best_time_of_day="morning", best_season="winter",
        description="Iconic 'Palace of Winds' with 953 small windows. The best exterior photo is taken across the street.",
        tags=["heritage", "photography", "icon", "pink city", "architecture"],
        attributes={"floors": 5, "windows": 953, "tip": "photograph from across the street"},
        opening_hours="9:00 AM - 5:00 PM",
        is_wheelchair_accessible=False,
    ),
    AttractionSeed(
        external_id="attr_JAI_003",
        name="Nahargarh Fort",
        city="Jaipur", city_code="JAI", state="Rajasthan",
        category="heritage",
        entry_fee=Decimal("50"), rating=Decimal("4.4"), review_count=18234,
        avg_duration_hours=Decimal("2.0"),
        latitude=Decimal("26.9420"), longitude=Decimal("75.8060"),
        photography_score=10, best_time_of_day="sunset", best_season="winter",
        description="Hillside fort with the best panoramic views of Jaipur city. Perfect for sunset photography.",
        tags=["heritage", "photography", "sunset", "viewpoint", "fort", "views"],
        attributes={"best_for": "sunset photography", "steps_to_climb": 200},
        opening_hours="10:00 AM - 5:30 PM",
    ),
    AttractionSeed(
        external_id="attr_JAI_004",
        name="Jantar Mantar",
        city="Jaipur", city_code="JAI", state="Rajasthan",
        category="museum",
        entry_fee=Decimal("200"), rating=Decimal("4.2"), review_count=14891,
        avg_duration_hours=Decimal("1.5"),
        latitude=Decimal("26.9246"), longitude=Decimal("75.8242"),
        photography_score=7, best_time_of_day="morning", best_season="winter",
        description="UNESCO World Heritage astronomical observatory with 19 architectural instruments. Built in 1724.",
        tags=["museum", "science", "heritage", "unesco", "history", "astronomy"],
        attributes={"unesco_heritage": True, "instruments": 19, "year_built": 1724},
        opening_hours="9:00 AM - 4:30 PM",
        is_wheelchair_accessible=True,
    ),
    AttractionSeed(
        external_id="attr_JAI_005",
        name="Johri Bazaar",
        city="Jaipur", city_code="JAI", state="Rajasthan",
        category="shopping",
        entry_fee=Decimal("0"), rating=Decimal("4.3"), review_count=9234,
        avg_duration_hours=Decimal("2.0"),
        latitude=Decimal("26.9228"), longitude=Decimal("75.8262"),
        photography_score=7, best_time_of_day="morning", best_season="winter",
        description="Jaipur's oldest jewellery market. Famous for Kundan, Meenakari jewellery, and precious gemstones.",
        tags=["shopping", "jewellery", "gems", "market", "photography", "culture"],
        attributes={"speciality": "Kundan Meenakari jewellery", "bargaining": True},
        opening_hours="10:00 AM - 8:00 PM",
    ),
]


# ---------------------------------------------------------------------------
# MUMBAI
# ---------------------------------------------------------------------------

MUMBAI_HOTELS: list[HotelSeed] = [
    HotelSeed(
        external_id="hotel_BOM_001",
        name="The Taj Mahal Palace",
        city="Mumbai", city_code="BOM", state="Maharashtra",
        star_rating=5, price_bucket="luxury",
        price_per_night_min=Decimal("22000"), price_per_night_max=Decimal("65000"),
        rating=Decimal("4.8"), review_count=12034,
        latitude=Decimal("18.9220"), longitude=Decimal("72.8332"),
        address="Apollo Bunder, Colaba, Mumbai",
        has_pool=True, has_gym=True, has_restaurant=True,
        chain_name="Taj Hotels",
        serves_vegetarian=True,
        description="Iconic luxury hotel overlooking the Gateway of India. Multiple award-winning restaurants, spa, and heritage architecture.",
        tags=["luxury", "iconic", "heritage", "photography", "gateway of india", "colaba"],
        attributes={"heritage_wing": True, "pool_type": "outdoor"},
    ),
    HotelSeed(
        external_id="hotel_BOM_002",
        name="Abode Bombay",
        city="Mumbai", city_code="BOM", state="Maharashtra",
        star_rating=4, price_bucket="mid-range",
        price_per_night_min=Decimal("5500"), price_per_night_max=Decimal("9000"),
        rating=Decimal("4.5"), review_count=734,
        latitude=Decimal("18.9254"), longitude=Decimal("72.8356"),
        address="YMCA Road, Colaba, Mumbai",
        has_restaurant=True, serves_vegetarian=True,
        description="Boutique design hotel in a heritage building in Colaba. Close to Leopold Café and Causeway.",
        tags=["boutique", "heritage", "colaba", "design hotel", "art deco"],
        attributes={"heritage_building": True, "art_collection": True},
    ),
    HotelSeed(
        external_id="hotel_BOM_003",
        name="Zostel Mumbai",
        city="Mumbai", city_code="BOM", state="Maharashtra",
        star_rating=2, price_bucket="budget",
        price_per_night_min=Decimal("700"), price_per_night_max=Decimal("1600"),
        rating=Decimal("4.1"), review_count=1823,
        latitude=Decimal("19.0550"), longitude=Decimal("72.8312"),
        address="Andheri West, Mumbai",
        has_restaurant=True, serves_vegetarian=True,
        description="Central backpacker hostel in Andheri West. Metro access, common lounge, and organised city tours.",
        tags=["budget", "hostel", "backpacker", "metro access", "social"],
        attributes={"dorm_available": True, "city_tours": True},
    ),
    HotelSeed(
        external_id="hotel_BOM_004",
        name="Trident Nariman Point",
        city="Mumbai", city_code="BOM", state="Maharashtra",
        star_rating=5, price_bucket="luxury",
        price_per_night_min=Decimal("14000"), price_per_night_max=Decimal("35000"),
        rating=Decimal("4.7"), review_count=4521,
        latitude=Decimal("18.9256"), longitude=Decimal("72.8242"),
        address="Nariman Point, Mumbai",
        has_pool=True, has_gym=True, has_restaurant=True,
        chain_name="Trident Hotels",
        serves_vegetarian=True,
        description="Modern business luxury hotel with sea views at Marine Drive. Oberoi Group property.",
        tags=["luxury", "sea view", "business", "marine drive", "nariman point"],
        attributes={"sea_view": True, "business_centre": True},
    ),
]

MUMBAI_RESTAURANTS: list[RestaurantSeed] = [
    RestaurantSeed(
        external_id="rest_BOM_001",
        name="Trishna",
        city="Mumbai", city_code="BOM", state="Maharashtra",
        price_bucket="mid-range", avg_cost_for_two=Decimal("1800"),
        rating=Decimal("4.5"), review_count=4231,
        cuisines=["Seafood", "Coastal Indian", "Goan"],
        latitude=Decimal("18.9236"), longitude=Decimal("72.8320"),
        address="7, Sai Baba Marg, Kala Ghoda, Fort",
        serves_breakfast=False, serves_lunch=True, serves_dinner=True,
        description="Legendary seafood restaurant in Kala Ghoda. Their butter garlic crab is a Mumbai institution.",
        tags=["seafood", "iconic", "kala ghoda", "must visit", "crab"],
        attributes={"famous_dish": "Butter Garlic Crab", "since_year": 1980},
    ),
    RestaurantSeed(
        external_id="rest_BOM_002",
        name="Sarkar Vada Pav",
        city="Mumbai", city_code="BOM", state="Maharashtra",
        price_bucket="budget", avg_cost_for_two=Decimal("100"),
        rating=Decimal("4.4"), review_count=8934,
        cuisines=["Street Food", "Indian", "Maharashtrian"],
        latitude=Decimal("18.9389"), longitude=Decimal("72.8360"),
        address="Dadar, Mumbai",
        is_vegetarian=True,
        serves_breakfast=True, serves_lunch=True, serves_dinner=False,
        description="Iconic Dadar vada pav stall. No frills, just the best Mumbai street food. Cash only.",
        tags=["street food", "vada pav", "local", "budget", "vegetarian", "iconic"],
        attributes={"cash_only": True, "famous_dish": "Vada Pav"},
    ),
    RestaurantSeed(
        external_id="rest_BOM_003",
        name="Britannia & Co.",
        city="Mumbai", city_code="BOM", state="Maharashtra",
        price_bucket="mid-range", avg_cost_for_two=Decimal("900"),
        rating=Decimal("4.5"), review_count=6712,
        cuisines=["Parsi", "Iranian", "Cafe"],
        latitude=Decimal("18.9283"), longitude=Decimal("72.8353"),
        address="Wakefield House, 11 Sprott Road, Ballard Estate",
        is_vegetarian=False,
        serves_breakfast=False, serves_lunch=True, serves_dinner=False,
        description="Legendary Parsi restaurant in Ballard Estate since 1923. Famous for Berry Pulao and Sali Boti.",
        tags=["parsi", "iranian", "iconic", "historic", "heritage", "lunch only"],
        attributes={"since_year": 1923, "famous_dish": "Berry Pulao", "lunch_only": True},
    ),
    RestaurantSeed(
        external_id="rest_BOM_004",
        name="Guru Kripa",
        city="Mumbai", city_code="BOM", state="Maharashtra",
        price_bucket="budget", avg_cost_for_two=Decimal("300"),
        rating=Decimal("4.3"), review_count=3421,
        cuisines=["North Indian", "Indian", "Chaat"],
        latitude=Decimal("18.9510"), longitude=Decimal("72.8354"),
        address="14, Sion Circle, Sion West",
        is_vegetarian=True, is_jain_friendly=True,
        serves_breakfast=True, serves_lunch=True, serves_dinner=True,
        description="Pure vegetarian restaurant famous for Rajkot lassi, Gujarati snacks, and chaats.",
        tags=["vegetarian", "chaat", "budget", "gujarati", "north indian", "jain"],
        attributes={"famous_dish": "Pav Bhaji", "famous_drink": "Rajkot Lassi"},
    ),
    RestaurantSeed(
        external_id="rest_BOM_005",
        name="The Table",
        city="Mumbai", city_code="BOM", state="Maharashtra",
        price_bucket="luxury", avg_cost_for_two=Decimal("3500"),
        rating=Decimal("4.6"), review_count=2134,
        cuisines=["European", "Contemporary", "International"],
        latitude=Decimal("18.9214"), longitude=Decimal("72.8321"),
        address="2nd Floor, Kaala Ghoda, Fort",
        is_vegetarian=False, is_gluten_free=False,
        serves_breakfast=False, serves_lunch=True, serves_dinner=True,
        description="Contemporary European fine dining. Chef Kelly Dowell's tasting menus change seasonally.",
        tags=["fine dining", "european", "contemporary", "tasting menu", "kala ghoda"],
        attributes={"tasting_menu": True, "reservations_required": True},
    ),
]

MUMBAI_ATTRACTIONS: list[AttractionSeed] = [
    AttractionSeed(
        external_id="attr_BOM_001",
        name="Gateway of India",
        city="Mumbai", city_code="BOM", state="Maharashtra",
        category="heritage",
        entry_fee=Decimal("0"), rating=Decimal("4.4"), review_count=45234,
        avg_duration_hours=Decimal("1.0"),
        latitude=Decimal("18.9220"), longitude=Decimal("72.8347"),
        photography_score=9, best_time_of_day="morning", best_season="winter",
        description="Iconic 26-metre arch monument built in Indo-Saracenic style. Overlooks Mumbai Harbour. Start of boat rides to Elephanta Island.",
        tags=["heritage", "iconic", "photography", "monument", "harbour", "history"],
        attributes={"year_built": 1924, "boat_rides_available": True},
        is_wheelchair_accessible=True,
    ),
    AttractionSeed(
        external_id="attr_BOM_002",
        name="Marine Drive",
        city="Mumbai", city_code="BOM", state="Maharashtra",
        category="nature",
        entry_fee=Decimal("0"), rating=Decimal("4.5"), review_count=28934,
        avg_duration_hours=Decimal("1.5"),
        latitude=Decimal("18.9420"), longitude=Decimal("72.8231"),
        photography_score=9, best_time_of_day="sunset", best_season="year-round",
        description="3.6km curved promenade along the Arabian Sea. 'Queen's Necklace' when seen from above at night.",
        tags=["sea", "promenade", "photography", "sunset", "walk", "nightlife"],
        attributes={"nickname": "Queen's Necklace", "length_km": 3.6},
        is_wheelchair_accessible=True,
    ),
    AttractionSeed(
        external_id="attr_BOM_003",
        name="Elephanta Caves",
        city="Mumbai", city_code="BOM", state="Maharashtra",
        category="heritage",
        entry_fee=Decimal("600"), rating=Decimal("4.3"), review_count=18923,
        avg_duration_hours=Decimal("3.0"),
        latitude=Decimal("18.9633"), longitude=Decimal("72.9315"),
        photography_score=8, best_time_of_day="morning", best_season="winter",
        description="UNESCO World Heritage cave complex on Elephanta Island. Dedicated to Lord Shiva with remarkable 6th-century sculptures.",
        tags=["heritage", "unesco", "caves", "sculpture", "history", "shiva"],
        attributes={"ferry_required": True, "unesco_heritage": True},
        requires_booking=False,
        opening_hours="9:00 AM - 5:30 PM (Closed Monday)",
    ),
    AttractionSeed(
        external_id="attr_BOM_004",
        name="Dharavi",
        city="Mumbai", city_code="BOM", state="Maharashtra",
        category="other",
        entry_fee=Decimal("0"), rating=Decimal("4.2"), review_count=5234,
        avg_duration_hours=Decimal("2.0"),
        latitude=Decimal("19.0396"), longitude=Decimal("72.8526"),
        photography_score=6, best_time_of_day="morning", best_season="winter",
        description="Asia's largest urban settlement and a hive of micro-industries. Guided tours available for responsible tourism.",
        tags=["culture", "reality tour", "industry", "urban", "social"],
        attributes={"guided_tour_recommended": True, "industries": ["leather", "pottery", "recycling"]},
        requires_booking=True,
    ),
    AttractionSeed(
        external_id="attr_BOM_005",
        name="Chhatrapati Shivaji Maharaj Terminus",
        city="Mumbai", city_code="BOM", state="Maharashtra",
        category="heritage",
        entry_fee=Decimal("0"), rating=Decimal("4.5"), review_count=23412,
        avg_duration_hours=Decimal("0.5"),
        latitude=Decimal("18.9401"), longitude=Decimal("72.8352"),
        photography_score=10, best_time_of_day="morning", best_season="year-round",
        description="UNESCO World Heritage railway station. Victorian Gothic Revival architecture. Built 1887, still fully operational.",
        tags=["heritage", "unesco", "photography", "architecture", "railway", "icon"],
        attributes={"unesco_heritage": True, "year_built": 1887, "still_operational": True},
        is_wheelchair_accessible=True,
        opening_hours="Open 24 hours",
    ),
]


# ---------------------------------------------------------------------------
# DELHI
# ---------------------------------------------------------------------------

DELHI_HOTELS: list[HotelSeed] = [
    HotelSeed(
        external_id="hotel_DEL_001",
        name="The Imperial New Delhi",
        city="Delhi", city_code="DEL", state="Delhi",
        star_rating=5, price_bucket="luxury",
        price_per_night_min=Decimal("18000"), price_per_night_max=Decimal("55000"),
        rating=Decimal("4.8"), review_count=6823,
        latitude=Decimal("28.6243"), longitude=Decimal("77.2218"),
        address="Janpath, New Delhi",
        has_pool=True, has_gym=True, has_restaurant=True,
        serves_vegetarian=True,
        description="Heritage luxury hotel on Janpath. Built 1931 with colonial architecture, art collection, and legendary Spice Route restaurant.",
        tags=["luxury", "heritage", "colonial", "photography", "art", "janpath"],
        attributes={"year_built": 1931, "art_collection": True, "heritage_hotel": True},
    ),
    HotelSeed(
        external_id="hotel_DEL_002",
        name="Zostel Delhi",
        city="Delhi", city_code="DEL", state="Delhi",
        star_rating=2, price_bucket="budget",
        price_per_night_min=Decimal("500"), price_per_night_max=Decimal("1200"),
        rating=Decimal("4.2"), review_count=2340,
        latitude=Decimal("28.6514"), longitude=Decimal("77.2398"),
        address="Paharganj, New Delhi",
        has_restaurant=True, serves_vegetarian=True,
        description="Zostel's Delhi outpost in Paharganj — backpacker hub with metro access and organised day trips.",
        tags=["budget", "hostel", "paharganj", "backpacker", "metro"],
        attributes={"dorm_available": True, "city_tours": True},
    ),
    HotelSeed(
        external_id="hotel_DEL_003",
        name="Lutyens Bungalow",
        city="Delhi", city_code="DEL", state="Delhi",
        star_rating=4, price_bucket="mid-range",
        price_per_night_min=Decimal("6500"), price_per_night_max=Decimal("12000"),
        rating=Decimal("4.5"), review_count=421,
        latitude=Decimal("28.6067"), longitude=Decimal("77.2146"),
        address="39 Prithviraj Road, Lutyens Delhi",
        has_restaurant=True, serves_vegetarian=True,
        description="Charming boutique guesthouse in a 1930s bungalow in Lutyens Zone. Garden, quiet residential area.",
        tags=["boutique", "heritage", "lutyens delhi", "garden", "residential", "quiet"],
        attributes={"heritage_bungalow": True, "garden": True, "quiet_area": True},
    ),
    HotelSeed(
        external_id="hotel_DEL_004",
        name="Bloom Hotel Connaught Place",
        city="Delhi", city_code="DEL", state="Delhi",
        star_rating=3, price_bucket="mid-range",
        price_per_night_min=Decimal("2500"), price_per_night_max=Decimal("4200"),
        rating=Decimal("4.3"), review_count=1823,
        latitude=Decimal("28.6315"), longitude=Decimal("77.2197"),
        address="Barakhamba Road, Connaught Place, New Delhi",
        has_restaurant=True, serves_vegetarian=True, has_gym=True,
        description="Modern business hotel in CP with excellent metro connectivity. Clean, contemporary, and good value.",
        tags=["mid-range", "business", "connaught place", "metro", "modern"],
        attributes={"metro_walk": "3 min"},
    ),
]

DELHI_RESTAURANTS: list[RestaurantSeed] = [
    RestaurantSeed(
        external_id="rest_DEL_001",
        name="Bukhara",
        city="Delhi", city_code="DEL", state="Delhi",
        price_bucket="luxury", avg_cost_for_two=Decimal("5000"),
        rating=Decimal("4.7"), review_count=3412,
        cuisines=["North Indian", "Frontier", "Tandoor"],
        latitude=Decimal("28.5997"), longitude=Decimal("77.2136"),
        address="ITC Maurya, Sardar Patel Marg",
        serves_breakfast=False, serves_lunch=True, serves_dinner=True,
        description="Legendary frontier cuisine restaurant in ITC Maurya. Dal Bukhara simmered for 18 hours. Preferred by world leaders.",
        tags=["legendary", "tandoor", "dal bukhara", "fine dining", "north indian"],
        attributes={"famous_dish": "Dal Bukhara", "since_year": 1977, "celebrity_dined": True},
    ),
    RestaurantSeed(
        external_id="rest_DEL_002",
        name="Karim's",
        city="Delhi", city_code="DEL", state="Delhi",
        price_bucket="budget", avg_cost_for_two=Decimal("500"),
        rating=Decimal("4.4"), review_count=12450,
        cuisines=["Mughlai", "North Indian", "Kebab"],
        latitude=Decimal("28.6506"), longitude=Decimal("77.2314"),
        address="16, Jama Masjid, Old Delhi",
        is_halal=True,
        serves_breakfast=True, serves_lunch=True, serves_dinner=True,
        description="Iconic Mughlai restaurant in Old Delhi since 1913. Nihari, Seekh Kebab, and Korma served since Mughal times.",
        tags=["mughlai", "halal", "old delhi", "iconic", "kebab", "history"],
        attributes={"since_year": 1913, "famous_dish": "Nihari", "halal_certified": True},
    ),
    RestaurantSeed(
        external_id="rest_DEL_003",
        name="Saravana Bhavan",
        city="Delhi", city_code="DEL", state="Delhi",
        price_bucket="budget", avg_cost_for_two=Decimal("400"),
        rating=Decimal("4.3"), review_count=8921,
        cuisines=["South Indian", "Tamil", "Thali"],
        latitude=Decimal("28.6306"), longitude=Decimal("77.2191"),
        address="Connaught Place, New Delhi",
        is_vegetarian=True, is_vegan_friendly=True,
        serves_breakfast=True, serves_lunch=True, serves_dinner=True,
        description="International South Indian vegetarian chain. Masala dosa and filter coffee are unmissable.",
        tags=["south indian", "vegetarian", "vegan", "dosa", "budget", "chain"],
        attributes={"famous_dish": "Masala Dosa", "chain_restaurant": True},
    ),
    RestaurantSeed(
        external_id="rest_DEL_004",
        name="Indian Accent",
        city="Delhi", city_code="DEL", state="Delhi",
        price_bucket="luxury", avg_cost_for_two=Decimal("6000"),
        rating=Decimal("4.8"), review_count=1823,
        cuisines=["Modern Indian", "Contemporary", "Fusion"],
        latitude=Decimal("28.5971"), longitude=Decimal("77.2098"),
        address="The Lodhi, Lodhi Road",
        serves_breakfast=False, serves_lunch=True, serves_dinner=True,
        description="Asia's #1 restaurant. Chef Manish Mehrotra's modern Indian tasting menus reinterpret classic dishes.",
        tags=["fine dining", "modern indian", "tasting menu", "award winning", "top 50"],
        attributes={"asia_rank": 1, "tasting_menu": True, "chef": "Manish Mehrotra"},
    ),
    RestaurantSeed(
        external_id="rest_DEL_005",
        name="Paranthe Wali Gali",
        city="Delhi", city_code="DEL", state="Delhi",
        price_bucket="budget", avg_cost_for_two=Decimal("200"),
        rating=Decimal("4.2"), review_count=15234,
        cuisines=["Street Food", "Indian", "Punjabi"],
        latitude=Decimal("28.6554"), longitude=Decimal("77.2293"),
        address="Chandni Chowk, Old Delhi",
        is_vegetarian=True,
        serves_breakfast=True, serves_lunch=True, serves_dinner=False,
        description="Famous lane of stuffed paratha shops in Chandni Chowk. Try aloo, paneer, and rabri paratha.",
        tags=["street food", "paratha", "chandni chowk", "old delhi", "vegetarian", "iconic"],
        attributes={"famous_dish": "Stuffed Paratha", "cash_only": True},
    ),
]

DELHI_ATTRACTIONS: list[AttractionSeed] = [
    AttractionSeed(
        external_id="attr_DEL_001",
        name="Red Fort",
        city="Delhi", city_code="DEL", state="Delhi",
        category="heritage",
        entry_fee=Decimal("250"), rating=Decimal("4.3"), review_count=42312,
        avg_duration_hours=Decimal("2.0"),
        latitude=Decimal("28.6562"), longitude=Decimal("77.2410"),
        photography_score=9, best_time_of_day="morning", best_season="winter",
        description="UNESCO-listed Mughal fort and former imperial residence. India's Independence Day celebrations held here.",
        tags=["heritage", "mughal", "unesco", "photography", "fort", "india gate"],
        attributes={"unesco_heritage": True, "year_built": 1639, "light_and_sound_show": True},
        is_wheelchair_accessible=True,
        opening_hours="9:30 AM - 4:30 PM (Closed Monday)",
    ),
    AttractionSeed(
        external_id="attr_DEL_002",
        name="Qutub Minar",
        city="Delhi", city_code="DEL", state="Delhi",
        category="heritage",
        entry_fee=Decimal("300"), rating=Decimal("4.5"), review_count=38721,
        avg_duration_hours=Decimal("1.5"),
        latitude=Decimal("28.5244"), longitude=Decimal("77.1855"),
        photography_score=9, best_time_of_day="morning", best_season="winter",
        description="UNESCO Heritage 73m minaret built in 1193 — the tallest brick minaret in the world. Mehrauli Archaeological Park surrounds it.",
        tags=["heritage", "unesco", "photography", "architecture", "mughal", "tall"],
        attributes={"height_meters": 73, "year_built": 1193, "unesco_heritage": True},
        is_wheelchair_accessible=True,
        opening_hours="Sunrise to Sunset",
    ),
    AttractionSeed(
        external_id="attr_DEL_003",
        name="Humayun's Tomb",
        city="Delhi", city_code="DEL", state="Delhi",
        category="heritage",
        entry_fee=Decimal("300"), rating=Decimal("4.5"), review_count=24512,
        avg_duration_hours=Decimal("1.5"),
        latitude=Decimal("28.5933"), longitude=Decimal("77.2507"),
        photography_score=9, best_time_of_day="morning", best_season="winter",
        description="16th-century UNESCO Mughal tomb that inspired the Taj Mahal. Beautiful Charbagh garden and red sandstone architecture.",
        tags=["heritage", "mughal", "unesco", "photography", "garden", "tomb"],
        attributes={"precursor_to": "Taj Mahal", "unesco_heritage": True},
        is_wheelchair_accessible=True,
        opening_hours="Sunrise to Sunset",
    ),
    AttractionSeed(
        external_id="attr_DEL_004",
        name="Chandni Chowk",
        city="Delhi", city_code="DEL", state="Delhi",
        category="shopping",
        entry_fee=Decimal("0"), rating=Decimal("4.2"), review_count=19823,
        avg_duration_hours=Decimal("3.0"),
        latitude=Decimal("28.6509"), longitude=Decimal("77.2291"),
        photography_score=8, best_time_of_day="morning", best_season="winter",
        description="Oldest market in Delhi — spice market, silver street, electronics bazaar, and legendary street food.",
        tags=["shopping", "market", "spices", "street food", "old delhi", "culture"],
        attributes={"markets": ["spices", "silver", "fabric", "street food"]},
        opening_hours="9:00 AM - 8:00 PM (Closed Monday)",
    ),
    AttractionSeed(
        external_id="attr_DEL_005",
        name="India Gate",
        city="Delhi", city_code="DEL", state="Delhi",
        category="heritage",
        entry_fee=Decimal("0"), rating=Decimal("4.5"), review_count=35234,
        avg_duration_hours=Decimal("1.0"),
        latitude=Decimal("28.6129"), longitude=Decimal("77.2295"),
        photography_score=8, best_time_of_day="evening", best_season="winter",
        description="War memorial arch on Rajpath honouring 70,000 soldiers of British India. Illuminated beautifully at night.",
        tags=["heritage", "monument", "photography", "evening", "night", "memorial"],
        attributes={"commemorates": "WWI soldiers", "year_built": 1931},
        is_wheelchair_accessible=True,
        opening_hours="Open 24 hours",
    ),
]


# ---------------------------------------------------------------------------
# MUNNAR (KERALA)
# ---------------------------------------------------------------------------

MUNNAR_HOTELS: list[HotelSeed] = [
    HotelSeed(
        external_id="hotel_MUN_001",
        name="Windermere Estate",
        city="Munnar", city_code="MUN", state="Kerala",
        star_rating=4, price_bucket="mid-range",
        price_per_night_min=Decimal("5000"), price_per_night_max=Decimal("9000"),
        rating=Decimal("4.7"), review_count=623,
        latitude=Decimal("10.1088"), longitude=Decimal("77.0644"),
        address="Pothamedu, Munnar, Kerala",
        has_pool=False, has_restaurant=True, serves_vegetarian=True,
        description="Charming tea estate bungalow with valley views. Plantation walks, nature trails, and home-cooked Kerala meals.",
        tags=["nature", "tea estate", "plantation", "photography", "peaceful", "eco"],
        attributes={"plantation_walks": True, "valley_view": True},
    ),
    HotelSeed(
        external_id="hotel_MUN_002",
        name="Spice Tree Munnar",
        city="Munnar", city_code="MUN", state="Kerala",
        star_rating=4, price_bucket="luxury",
        price_per_night_min=Decimal("10000"), price_per_night_max=Decimal("18000"),
        rating=Decimal("4.8"), review_count=412,
        latitude=Decimal("10.1024"), longitude=Decimal("77.0538"),
        address="Murugali Road, Munnar",
        has_pool=True, has_restaurant=True, serves_vegetarian=True,
        description="Award-winning hillside resort with infinity pool overlooking tea plantations. Ayurvedic spa and organic garden.",
        tags=["luxury", "nature", "photography", "spa", "pool", "tea plantation"],
        attributes={"infinity_pool": True, "ayurvedic_spa": True, "organic_garden": True},
    ),
    HotelSeed(
        external_id="hotel_MUN_003",
        name="Munnar Green View Homestay",
        city="Munnar", city_code="MUN", state="Kerala",
        star_rating=2, price_bucket="budget",
        price_per_night_min=Decimal("800"), price_per_night_max=Decimal("1800"),
        rating=Decimal("4.3"), review_count=892,
        latitude=Decimal("10.0889"), longitude=Decimal("77.0602"),
        address="Pallivasal, Munnar, Kerala",
        has_pool=False, has_restaurant=True, serves_vegetarian=True,
        description="Friendly family-run homestay with mountain views. Home-cooked Kerala breakfast included.",
        tags=["homestay", "budget", "nature", "kerala", "mountain view", "authentic"],
        attributes={"breakfast_included": True, "home_cooked_meals": True},
    ),
]

MUNNAR_RESTAURANTS: list[RestaurantSeed] = [
    RestaurantSeed(
        external_id="rest_MUN_001",
        name="Saravana Bhavan Munnar",
        city="Munnar", city_code="MUN", state="Kerala",
        price_bucket="budget", avg_cost_for_two=Decimal("300"),
        rating=Decimal("4.1"), review_count=892,
        cuisines=["South Indian", "Kerala", "Tamil"],
        latitude=Decimal("10.0890"), longitude=Decimal("77.0603"),
        address="Munnar Town",
        is_vegetarian=True,
        serves_breakfast=True, serves_lunch=True, serves_dinner=True,
        description="Reliable South Indian vegetarian chain. Appam, puttu, and Kerala thali.",
        tags=["south indian", "vegetarian", "budget", "local", "kerala"],
        attributes={"famous_dish": "Appam with Stew"},
    ),
    RestaurantSeed(
        external_id="rest_MUN_002",
        name="Rapsy Restaurant",
        city="Munnar", city_code="MUN", state="Kerala",
        price_bucket="mid-range", avg_cost_for_two=Decimal("700"),
        rating=Decimal("4.4"), review_count=2341,
        cuisines=["Kerala", "Seafood", "Coastal"],
        latitude=Decimal("10.0889"), longitude=Decimal("77.0617"),
        address="Munnar Town, Near Bus Stand",
        is_vegetarian=False,
        serves_breakfast=True, serves_lunch=True, serves_dinner=True,
        description="Popular family restaurant in Munnar town. Known for Karimeen Pollichathu (pearl spot fish in banana leaf) and Kerala fish curry.",
        tags=["kerala", "seafood", "local favourite", "karimeen"],
        attributes={"famous_dish": "Karimeen Pollichathu"},
    ),
    RestaurantSeed(
        external_id="rest_MUN_003",
        name="Sri Mahavishnu Bhojanalaya",
        city="Munnar", city_code="MUN", state="Kerala",
        price_bucket="budget", avg_cost_for_two=Decimal("200"),
        rating=Decimal("4.0"), review_count=1023,
        cuisines=["South Indian", "Kerala", "Thali"],
        latitude=Decimal("10.0882"), longitude=Decimal("77.0609"),
        address="Munnar Town Market",
        is_vegetarian=True, is_vegan_friendly=True,
        serves_breakfast=True, serves_lunch=True, serves_dinner=False,
        description="Simple vegetarian eatery serving Kerala sadya on banana leaf. Opens early for breakfast idli and dosa.",
        tags=["vegetarian", "vegan", "budget", "sadya", "banana leaf", "local"],
        attributes={"famous_dish": "Kerala Sadya", "early_opening": True},
    ),
]

MUNNAR_ATTRACTIONS: list[AttractionSeed] = [
    AttractionSeed(
        external_id="attr_MUN_001",
        name="Eravikulam National Park",
        city="Munnar", city_code="MUN", state="Kerala",
        category="nature",
        entry_fee=Decimal("125"), rating=Decimal("4.5"), review_count=12431,
        avg_duration_hours=Decimal("3.0"),
        latitude=Decimal("10.1667"), longitude=Decimal("77.0667"),
        photography_score=9, best_time_of_day="morning", best_season="winter",
        description="Home to the endangered Nilgiri Tahr. Neelakurinji flowers bloom once every 12 years. UNESCO biosphere.",
        tags=["nature", "wildlife", "photography", "tahr", "national park", "trekking"],
        attributes={"nilgiri_tahr": True, "neelakurinji_bloom": "every 12 years"},
        requires_booking=True,
        is_wheelchair_accessible=False,
        opening_hours="7:30 AM - 4:00 PM (Closed during calving season)",
    ),
    AttractionSeed(
        external_id="attr_MUN_002",
        name="Mattupetty Dam",
        city="Munnar", city_code="MUN", state="Kerala",
        category="nature",
        entry_fee=Decimal("30"), rating=Decimal("4.2"), review_count=8923,
        avg_duration_hours=Decimal("1.5"),
        latitude=Decimal("10.1487"), longitude=Decimal("77.1101"),
        photography_score=8, best_time_of_day="morning", best_season="winter",
        description="Serene shola-lake dam surrounded by grasslands and tea plantations. Boating available.",
        tags=["nature", "dam", "lake", "photography", "boating", "scenic"],
        attributes={"boating": True, "surrounding": "tea plantations"},
        opening_hours="9:00 AM - 5:00 PM",
    ),
    AttractionSeed(
        external_id="attr_MUN_003",
        name="Tea Museum Munnar",
        city="Munnar", city_code="MUN", state="Kerala",
        category="museum",
        entry_fee=Decimal("75"), rating=Decimal("4.1"), review_count=5234,
        avg_duration_hours=Decimal("1.5"),
        latitude=Decimal("10.0877"), longitude=Decimal("77.0601"),
        photography_score=6, best_time_of_day="morning", best_season="year-round",
        description="Tata Tea museum explaining the history of tea cultivation in Munnar. Factory tour, tasting room, and photo gallery.",
        tags=["museum", "tea", "history", "tasting", "culture", "factory"],
        attributes={"tea_tasting": True, "factory_tour": True, "tata_tea": True},
        opening_hours="9:00 AM - 4:00 PM (Closed Monday)",
    ),
    AttractionSeed(
        external_id="attr_MUN_004",
        name="Top Station",
        city="Munnar", city_code="MUN", state="Kerala",
        category="nature",
        entry_fee=Decimal("0"), rating=Decimal("4.3"), review_count=7812,
        avg_duration_hours=Decimal("1.0"),
        latitude=Decimal("10.1896"), longitude=Decimal("77.1698"),
        photography_score=10, best_time_of_day="morning", best_season="winter",
        description="Highest point in Munnar at 1,700m. Panoramic views over Tamil Nadu and Kerala. Perfect for sunrise photography.",
        tags=["nature", "photography", "viewpoint", "sunrise", "hill station", "scenic"],
        attributes={"altitude_meters": 1700, "best_for": "sunrise photography"},
        opening_hours="Open 24 hours",
    ),
]


# ---------------------------------------------------------------------------
# Aggregated catalogue (all cities)
# ---------------------------------------------------------------------------

ALL_HOTELS: list[HotelSeed] = (
    GOA_HOTELS + JAIPUR_HOTELS + MUMBAI_HOTELS + DELHI_HOTELS + MUNNAR_HOTELS
)
ALL_RESTAURANTS: list[RestaurantSeed] = (
    GOA_RESTAURANTS + JAIPUR_RESTAURANTS + MUMBAI_RESTAURANTS + DELHI_RESTAURANTS + MUNNAR_RESTAURANTS
)
ALL_ATTRACTIONS: list[AttractionSeed] = (
    GOA_ATTRACTIONS + JAIPUR_ATTRACTIONS + MUMBAI_ATTRACTIONS + DELHI_ATTRACTIONS + MUNNAR_ATTRACTIONS
)

# Supported cities for search autocomplete
CITY_CATALOGUE: list[dict] = [
    {"name": "Goa", "code": "GOA", "state": "Goa", "country": "IN",
     "latitude": "15.2993", "longitude": "74.1240", "type": "beach destination"},
    {"name": "Jaipur", "code": "JAI", "state": "Rajasthan", "country": "IN",
     "latitude": "26.9124", "longitude": "75.7873", "type": "heritage city"},
    {"name": "Mumbai", "code": "BOM", "state": "Maharashtra", "country": "IN",
     "latitude": "19.0760", "longitude": "72.8777", "type": "metro city"},
    {"name": "Delhi", "code": "DEL", "state": "Delhi", "country": "IN",
     "latitude": "28.7041", "longitude": "77.1025", "type": "metro city"},
    {"name": "Munnar", "code": "MUN", "state": "Kerala", "country": "IN",
     "latitude": "10.0889", "longitude": "77.0595", "type": "hill station"},
    {"name": "Agra", "code": "AGR", "state": "Uttar Pradesh", "country": "IN",
     "latitude": "27.1767", "longitude": "78.0081", "type": "heritage city"},
    {"name": "Varanasi", "code": "VNS", "state": "Uttar Pradesh", "country": "IN",
     "latitude": "25.3176", "longitude": "82.9739", "type": "religious city"},
    {"name": "Manali", "code": "KUL", "state": "Himachal Pradesh", "country": "IN",
     "latitude": "32.2396", "longitude": "77.1887", "type": "hill station"},
    {"name": "Darjeeling", "code": "DAR", "state": "West Bengal", "country": "IN",
     "latitude": "27.0360", "longitude": "88.2627", "type": "hill station"},
    {"name": "Coorg", "code": "CRG", "state": "Karnataka", "country": "IN",
     "latitude": "12.4244", "longitude": "75.7382", "type": "hill station"},
    {"name": "Hampi", "code": "HMP", "state": "Karnataka", "country": "IN",
     "latitude": "15.3350", "longitude": "76.4600", "type": "heritage site"},
    {"name": "Rishikesh", "code": "RSH", "state": "Uttarakhand", "country": "IN",
     "latitude": "30.0869", "longitude": "78.2676", "type": "adventure destination"},
    {"name": "Leh", "code": "IXL", "state": "Ladakh", "country": "IN",
     "latitude": "34.1526", "longitude": "77.5771", "type": "adventure destination"},
    {"name": "Udaipur", "code": "UDR", "state": "Rajasthan", "country": "IN",
     "latitude": "24.5854", "longitude": "73.7125", "type": "heritage city"},
    {"name": "Kerala", "code": "COK", "state": "Kerala", "country": "IN",
     "latitude": "10.8505", "longitude": "76.2711", "type": "backwaters"},
]
