/**
 * Domain enumerations — TypeScript equivalents of schemas/enums.py
 *
 * Pattern: `as const` objects give runtime values; type aliases give
 * compile-time type narrowing. Both are exported.
 *
 * IMPORTANT: Keep these in sync with the Python enums.
 * Phase 2+: Auto-generate from /api/openapi.json via openapi-typescript.
 */

// ---------------------------------------------------------------------------
// Transport
// ---------------------------------------------------------------------------

export const TransportMode = {
  TRAIN:  "train",
  FLIGHT: "flight",
  BUS:    "bus",
  CAR:    "car",
  METRO:  "metro",
  AUTO:   "auto",
  WALK:   "walk",
} as const;
export type TransportMode = typeof TransportMode[keyof typeof TransportMode];

export const SeatClass = {
  SLEEPER:         "SL",
  THIRD_AC:        "3A",
  SECOND_AC:       "2A",
  FIRST_AC:        "1A",
  FIRST_CLASS:     "FC",
  SECOND_SITTING:  "2S",
  AC_CHAIR_CAR:    "CC",
  ECONOMY:         "economy",
  BUSINESS:        "business",
  SEATER:          "seater",
  SLEEPER_BUS:     "sleeper_bus",
  VOLVO:           "volvo",
} as const;
export type SeatClass = typeof SeatClass[keyof typeof SeatClass];

export const AvailabilityIndicator = {
  HIGH:    "high",
  MEDIUM:  "medium",
  LOW:     "low",
  UNKNOWN: "unknown",
} as const;
export type AvailabilityIndicator = typeof AvailabilityIndicator[keyof typeof AvailabilityIndicator];

// ---------------------------------------------------------------------------
// Content
// ---------------------------------------------------------------------------

export const ContentType = {
  HOTEL:       "hotel",
  RESTAURANT:  "restaurant",
  ATTRACTION:  "attraction",
} as const;
export type ContentType = typeof ContentType[keyof typeof ContentType];

export const MealType = {
  BREAKFAST: "breakfast",
  BRUNCH:    "brunch",
  LUNCH:     "lunch",
  SNACK:     "snack",
  DINNER:    "dinner",
} as const;
export type MealType = typeof MealType[keyof typeof MealType];

export const AttractionCategory = {
  HISTORICAL:    "historical",
  RELIGIOUS:     "religious",
  NATURAL:       "natural",
  ADVENTURE:     "adventure",
  CULTURAL:      "cultural",
  ENTERTAINMENT: "entertainment",
  VIEWPOINT:     "viewpoint",
  MARKET:        "market",
  BEACH:         "beach",
  WILDLIFE:      "wildlife",
} as const;
export type AttractionCategory = typeof AttractionCategory[keyof typeof AttractionCategory];

export const BestTimeOfDay = {
  MORNING:   "morning",
  AFTERNOON: "afternoon",
  EVENING:   "evening",
  ANYTIME:   "anytime",
} as const;
export type BestTimeOfDay = typeof BestTimeOfDay[keyof typeof BestTimeOfDay];

// ---------------------------------------------------------------------------
// Preferences
// ---------------------------------------------------------------------------

export const DietaryPreference = {
  VEGETARIAN:     "vegetarian",
  VEGAN:          "vegan",
  JAIN:           "jain",
  HALAL:          "halal",
  NON_VEGETARIAN: "non_vegetarian",
  GLUTEN_FREE:    "gluten_free",
  DAIRY_FREE:     "dairy_free",
} as const;
export type DietaryPreference = typeof DietaryPreference[keyof typeof DietaryPreference];

export const TravelInterest = {
  PHOTOGRAPHY:  "photography",
  HERITAGE:     "heritage",
  ADVENTURE:    "adventure",
  FOOD:         "food",
  NATURE:       "nature",
  SPIRITUALITY: "spirituality",
  SHOPPING:     "shopping",
  ART:          "art",
  WILDLIFE:     "wildlife",
  BEACH:        "beach",
  NIGHTLIFE:    "nightlife",
} as const;
export type TravelInterest = typeof TravelInterest[keyof typeof TravelInterest];

export const TravelerPace = {
  RELAXED:  "relaxed",
  MODERATE: "moderate",
  PACKED:   "packed",
} as const;
export type TravelerPace = typeof TravelerPace[keyof typeof TravelerPace];

export const AccommodationStyle = {
  HOSTEL:    "hostel",
  BUDGET:    "budget",
  MID_RANGE: "mid_range",
  BOUTIQUE:  "boutique",
  LUXURY:    "luxury",
} as const;
export type AccommodationStyle = typeof AccommodationStyle[keyof typeof AccommodationStyle];

// ---------------------------------------------------------------------------
// Budget
// ---------------------------------------------------------------------------

export const BudgetBucket = {
  BUDGET:    "budget",
  MID_RANGE: "mid_range",
  LUXURY:    "luxury",
} as const;
export type BudgetBucket = typeof BudgetBucket[keyof typeof BudgetBucket];

// ---------------------------------------------------------------------------
// Trip lifecycle
// ---------------------------------------------------------------------------

export const TripStatus = {
  PENDING:    "pending",
  GENERATING: "generating",
  COMPLETED:  "completed",
  FAILED:     "failed",
  ARCHIVED:   "archived",
} as const;
export type TripStatus = typeof TripStatus[keyof typeof TripStatus];

// ---------------------------------------------------------------------------
// Replanning
// ---------------------------------------------------------------------------

export const ReplanTrigger = {
  USER_REQUEST:        "user_request",
  WEATHER_ADVISORY:    "weather_advisory",
  TRANSPORT_CANCELLED: "transport_cancelled",
  BUDGET_CHANGE:       "budget_change",
  DATE_CHANGE:         "date_change",
  PREFERENCE_CHANGE:   "preference_change",
} as const;
export type ReplanTrigger = typeof ReplanTrigger[keyof typeof ReplanTrigger];
