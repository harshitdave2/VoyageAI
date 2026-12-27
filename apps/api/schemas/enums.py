"""
Domain enumerations.

All application-wide enums live here. Rules:
  - Always subclass both `str` and `Enum` so values serialize to their
    string form in JSON (not the enum name).
  - Use UPPER_SNAKE_CASE for member names, lowercase snake_case for values.
  - Never use integer enums — changing ordinal positions breaks wire formats.
  - Add new members to the END of each enum; never insert or remove members
    in a released version without a versioned migration plan.
"""

from enum import Enum


# ---------------------------------------------------------------------------
# Transport
# ---------------------------------------------------------------------------

class TransportMode(str, Enum):
    """Physical modes of travel available for route planning."""
    TRAIN  = "train"
    FLIGHT = "flight"
    BUS    = "bus"
    CAR    = "car"
    METRO  = "metro"
    AUTO   = "auto"    # Auto-rickshaw / tuk-tuk
    WALK   = "walk"


class SeatClass(str, Enum):
    """
    Seat class codes for Indian Railways and flights.
    IR codes follow the official IRCTC abbreviation scheme.
    """
    # Indian Railways
    SLEEPER       = "SL"   # Sleeper Class (non-AC)
    THIRD_AC      = "3A"   # Third AC
    SECOND_AC     = "2A"   # Second AC
    FIRST_AC      = "1A"   # First AC
    FIRST_CLASS   = "FC"   # First Class (non-AC)
    SECOND_SITTING = "2S"  # Second Sitting (non-AC, short routes)
    AC_CHAIR_CAR  = "CC"   # AC Chair Car (Shatabdi-style)
    # Flights
    ECONOMY   = "economy"
    BUSINESS  = "business"
    # Bus
    SEATER    = "seater"
    SLEEPER_BUS = "sleeper_bus"
    VOLVO     = "volvo"


class AvailabilityIndicator(str, Enum):
    """
    Coarse availability signal for transport seats / hotel rooms.
    Exact counts are provider-specific and not always available.
    """
    HIGH    = "high"      # Many seats / rooms available
    MEDIUM  = "medium"    # Limited availability
    LOW     = "low"       # Almost sold out
    UNKNOWN = "unknown"   # Availability data not retrieved


# ---------------------------------------------------------------------------
# Content & Recommendations
# ---------------------------------------------------------------------------

class ContentType(str, Enum):
    """Discriminator for the unified content_catalogue table."""
    HOTEL       = "hotel"
    RESTAURANT  = "restaurant"
    ATTRACTION  = "attraction"


class MealType(str, Enum):
    BREAKFAST = "breakfast"
    BRUNCH    = "brunch"
    LUNCH     = "lunch"
    SNACK     = "snack"
    DINNER    = "dinner"


class AttractionCategory(str, Enum):
    HISTORICAL    = "historical"
    RELIGIOUS     = "religious"
    NATURAL       = "natural"
    ADVENTURE     = "adventure"
    CULTURAL      = "cultural"
    ENTERTAINMENT = "entertainment"
    VIEWPOINT     = "viewpoint"
    MARKET        = "market"
    BEACH         = "beach"
    WILDLIFE      = "wildlife"


class BestTimeOfDay(str, Enum):
    MORNING   = "morning"    # 06:00 – 11:00
    AFTERNOON = "afternoon"  # 11:00 – 16:00
    EVENING   = "evening"    # 16:00 – 21:00
    ANYTIME   = "anytime"


# ---------------------------------------------------------------------------
# Traveler Preferences
# ---------------------------------------------------------------------------

class DietaryPreference(str, Enum):
    """
    Dietary restrictions a traveler follows.
    Multiple values may apply simultaneously (e.g. vegan + gluten_free).
    """
    VEGETARIAN      = "vegetarian"
    VEGAN           = "vegan"
    JAIN            = "jain"            # Strict vegetarian; no root vegetables
    HALAL           = "halal"
    NON_VEGETARIAN  = "non_vegetarian"  # Explicitly no restriction
    GLUTEN_FREE     = "gluten_free"
    DAIRY_FREE      = "dairy_free"


class TravelInterest(str, Enum):
    """Areas of interest that influence attraction ranking."""
    PHOTOGRAPHY  = "photography"
    HERITAGE     = "heritage"
    ADVENTURE    = "adventure"
    FOOD         = "food"
    NATURE       = "nature"
    SPIRITUALITY = "spirituality"
    SHOPPING     = "shopping"
    ART          = "art"
    WILDLIFE     = "wildlife"
    BEACH        = "beach"
    NIGHTLIFE    = "nightlife"


class TravelerPace(str, Enum):
    """
    How densely the traveler wants activities scheduled per day.
      relaxed:  2-3 activities, long breaks, minimal rushing
      moderate: 3-5 activities, balanced exploration
      packed:   5+ activities, early starts, maximise sightseeing
    """
    RELAXED  = "relaxed"
    MODERATE = "moderate"
    PACKED   = "packed"


class AccommodationStyle(str, Enum):
    HOSTEL    = "hostel"     # Dormitory / backpacker
    BUDGET    = "budget"     # 1-2 star hotel / guesthouse
    MID_RANGE = "mid_range"  # 3-star hotel
    BOUTIQUE  = "boutique"   # Design / heritage property
    LUXURY    = "luxury"     # 4-5 star hotel / resort


# ---------------------------------------------------------------------------
# Budget
# ---------------------------------------------------------------------------

class BudgetBucket(str, Enum):
    """
    Coarse price tier derived from budget_per_night.
    Used for catalogue filtering and display labels.
    Thresholds defined in schemas/constants.py.
    """
    BUDGET    = "budget"     # < ₹1,500 / night
    MID_RANGE = "mid_range"  # ₹1,500 – ₹5,000 / night
    LUXURY    = "luxury"     # > ₹5,000 / night


# ---------------------------------------------------------------------------
# Trip Lifecycle
# ---------------------------------------------------------------------------

class TripStatus(str, Enum):
    """
    State machine for a trip record.
    Allowed transitions:
      PENDING → GENERATING → COMPLETED
      PENDING → FAILED
      GENERATING → FAILED
      COMPLETED → ARCHIVED
    """
    PENDING    = "pending"     # Request received, generation not started
    GENERATING = "generating"  # AI is actively generating (SSE stream is live)
    COMPLETED  = "completed"   # Itinerary saved and readable
    FAILED     = "failed"      # Generation or persistence failed
    ARCHIVED   = "archived"    # Soft-archived by user; excluded from lists


# ---------------------------------------------------------------------------
# Replanning (Phase 3+)
# ---------------------------------------------------------------------------

class ReplanTrigger(str, Enum):
    """
    Records why an itinerary was replanned.
    Stored in itineraries.replan_trigger for analytics.
    """
    USER_REQUEST         = "user_request"
    WEATHER_ADVISORY     = "weather_advisory"
    TRANSPORT_CANCELLED  = "transport_cancelled"
    BUDGET_CHANGE        = "budget_change"
    DATE_CHANGE          = "date_change"
    PREFERENCE_CHANGE    = "preference_change"
