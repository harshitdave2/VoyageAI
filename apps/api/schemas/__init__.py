"""
Schemas package — public API surface.

Import from here in routers, services, and tests.
Do NOT import from submodules directly outside this package
(use `from schemas import TripRequest`, not `from schemas.trip import TripRequest`).
This gives us freedom to reorganise submodules without breaking callers.
"""

# Enums
from schemas.enums import (
    AccommodationStyle,
    AttractionCategory,
    AvailabilityIndicator,
    BestTimeOfDay,
    BudgetBucket,
    ContentType,
    DietaryPreference,
    MealType,
    ReplanTrigger,
    SeatClass,
    TransportMode,
    TravelInterest,
    TravelerPace,
    TripStatus,
)

# Constants
from schemas.constants import (
    MAX_TRAVELERS,
    MAX_TRIP_DAYS,
    MIN_DAILY_BUDGET_PER_PERSON,
    MIN_TRAVELERS,
    MIN_TRIP_DAYS,
)

# Domain schemas
from schemas.budget import BudgetAllocation, BudgetRequest, BudgetSummary, DailyBudget
from schemas.itinerary import DayActivity, DayPlan, GenerationMetadata, ItineraryResponse, ItinerarySummary
from schemas.location import City, CityPair, Coordinates
from schemas.preferences import TravelerPreferences
from schemas.recommendations import (
    AttractionRecommendation,
    HotelRecommendation,
    RecommendationContext,
    RestaurantRecommendation,
    ScoringMetadata,
)
from schemas.streaming import (
    BudgetChunk,
    DayChunk,
    DoneChunk,
    ErrorChunk,
    ExplanationChunk,
    ItineraryChunk,
    ItineraryChunkAdapter,
    StatusChunk,
    TransportChunk,
    format_sse_event,
)
from schemas.transport import SeatClassOption, TransportDecision, TransportOption
from schemas.trip import TripListResponse, TripRequest, TripResponse, TripSummary

# API contracts
from schemas.api.auth import (
    LoginRequest,
    LogoutRequest,
    PasswordChangeRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    UserResponse,
)
from schemas.api.common import ErrorResponse, PaginatedResponse, PaginationMeta
from schemas.api.health import HealthResponse
from schemas.api.itinerary import (
    GenerateItineraryRequest,
    GenerateItineraryResponse,
    ItineraryDetailResponse,
    ItineraryVersionListResponse,
)
from schemas.api.trips import (
    CreateTripRequest,
    CreateTripResponse,
    ShareTripResponse,
    TripDetailResponse,
    UpdateTripRequest,
)

__all__ = [
    # Enums
    "AccommodationStyle", "AttractionCategory", "AvailabilityIndicator",
    "BestTimeOfDay", "BudgetBucket", "ContentType", "DietaryPreference",
    "MealType", "ReplanTrigger", "SeatClass", "TransportMode",
    "TravelInterest", "TravelerPace", "TripStatus",
    # Constants
    "MAX_TRAVELERS", "MAX_TRIP_DAYS", "MIN_DAILY_BUDGET_PER_PERSON",
    "MIN_TRAVELERS", "MIN_TRIP_DAYS",
    # Domain
    "BudgetAllocation", "BudgetRequest", "BudgetSummary", "DailyBudget",
    "DayActivity", "DayPlan", "GenerationMetadata", "ItineraryResponse", "ItinerarySummary",
    "City", "CityPair", "Coordinates",
    "TravelerPreferences",
    "AttractionRecommendation", "HotelRecommendation", "RecommendationContext",
    "RestaurantRecommendation", "ScoringMetadata",
    "BudgetChunk", "DayChunk", "DoneChunk", "ErrorChunk", "ExplanationChunk",
    "ItineraryChunk", "ItineraryChunkAdapter", "StatusChunk", "TransportChunk",
    "format_sse_event",
    "SeatClassOption", "TransportDecision", "TransportOption",
    "TripListResponse", "TripRequest", "TripResponse", "TripSummary",
    # API
    "LoginRequest", "LogoutRequest", "PasswordChangeRequest", "RefreshRequest",
    "RegisterRequest", "RegisterResponse", "TokenResponse", "UserResponse",
    "ProfileUpdateRequest", "ProfileResponse",
    "ErrorResponse", "PaginatedResponse", "PaginationMeta",
    "HealthResponse",
    "GenerateItineraryRequest", "GenerateItineraryResponse",
    "ItineraryDetailResponse", "ItineraryVersionListResponse",
    "CreateTripRequest", "CreateTripResponse", "ShareTripResponse",
    "TripDetailResponse", "UpdateTripRequest",
]
