"""
Models package — AI Travel Planning Platform
============================================

All ORM model classes are defined in sqlalchemy_models.py and re-exported
here so that:
  1. Alembic's env.py discovers every table via `import models`
     (it imports Base.metadata, which is populated at class-definition time).
  2. Application code has a single clean import surface:
         from models import User, Trip, Itinerary, ...

Import order: identity → trips → content → analytics → auth
"""

from models.sqlalchemy_models import (
    # ---- Enums ---------------------------------------------------------------
    AccommodationStyle,
    AttractionCategory,
    ItineraryItemType,
    PriceBucket,
    RecommendationServiceType,
    TransportAvailability,
    TransportMode,
    TravelPace,
    TripStatus,
    UserRole,
    # ---- Core identity -------------------------------------------------------
    User,
    UserProfile,
    # ---- Trip domain ---------------------------------------------------------
    Trip,
    TripPreferences,
    Itinerary,
    ItineraryItem,
    TransportOption,
    BudgetAllocation,
    # ---- Content catalogue ---------------------------------------------------
    Hotel,
    Restaurant,
    Attraction,
    ContentCatalogue,
    # ---- Social / saved ------------------------------------------------------
    SavedTrip,
    # ---- Analytics & history -------------------------------------------------
    TravelHistory,
    RecommendationLog,
    # ---- Auth ----------------------------------------------------------------
    RefreshToken,
)

__all__: list[str] = [
    # Enums
    "UserRole",
    "TripStatus",
    "AccommodationStyle",
    "TravelPace",
    "PriceBucket",
    "TransportMode",
    "ItineraryItemType",
    "AttractionCategory",
    "RecommendationServiceType",
    "TransportAvailability",
    # Core identity
    "User",
    "UserProfile",
    # Trip domain
    "Trip",
    "TripPreferences",
    "Itinerary",
    "ItineraryItem",
    "TransportOption",
    "BudgetAllocation",
    # Content catalogue
    "Hotel",
    "Restaurant",
    "Attraction",
    "ContentCatalogue",
    # Social / saved
    "SavedTrip",
    # Analytics & history
    "TravelHistory",
    "RecommendationLog",
    # Auth
    "RefreshToken",
]
