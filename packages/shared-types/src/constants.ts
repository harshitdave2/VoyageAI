/**
 * Domain constants — TypeScript equivalents of schemas/constants.py
 *
 * Used by frontend validation helpers and UI display logic.
 * All monetary values are in INR.
 */

// Trip constraints
export const MIN_TRIP_DAYS = 1;
export const MAX_TRIP_DAYS = 30;
export const MIN_TRAVELERS = 1;
export const MAX_TRAVELERS = 12;

// Budget constraints
export const MIN_DAILY_BUDGET_PER_PERSON = 500;
export const MAX_TOTAL_BUDGET = 10_000_000;
export const MIN_TOTAL_BUDGET = 500;

// Budget bucket thresholds (hotel price per night, INR)
export const BUDGET_HOTEL_MAX = 1_500;
export const MID_RANGE_HOTEL_MAX = 5_000;

// Default budget allocation weights
export const BUDGET_WEIGHTS = {
  transport:  0.30,
  hotel:      0.35,
  food:       0.20,
  activities: 0.10,
  misc:       0.05,
} as const;

// Content scoring
export const PHOTOGRAPHY_SCORE_MIN = 1;
export const PHOTOGRAPHY_SCORE_MAX = 10;
export const RATING_MIN = 0.0;
export const RATING_MAX = 5.0;

// Currency
export const DEFAULT_CURRENCY = "INR";
export const SUPPORTED_CURRENCIES = ["INR"] as const;
export type SupportedCurrency = typeof SUPPORTED_CURRENCIES[number];

// Streaming
export const ITINERARY_GENERATION_STEPS = 5;

// Display labels for enum values
export const TRANSPORT_MODE_LABELS: Record<string, string> = {
  train:  "Train",
  flight: "Flight",
  bus:    "Bus",
  car:    "Car",
  metro:  "Metro",
  auto:   "Auto-Rickshaw",
  walk:   "Walk",
};

export const DIETARY_PREFERENCE_LABELS: Record<string, string> = {
  vegetarian:     "Vegetarian",
  vegan:          "Vegan",
  jain:           "Jain",
  halal:          "Halal",
  non_vegetarian: "No Restriction",
  gluten_free:    "Gluten-Free",
  dairy_free:     "Dairy-Free",
};

export const TRAVELER_PACE_LABELS: Record<string, string> = {
  relaxed:  "Relaxed (2–3 activities/day)",
  moderate: "Moderate (3–5 activities/day)",
  packed:   "Packed (5+ activities/day)",
};

export const ACCOMMODATION_STYLE_LABELS: Record<string, string> = {
  hostel:    "Hostel",
  budget:    "Budget Hotel",
  mid_range: "Mid-Range Hotel",
  boutique:  "Boutique / Heritage",
  luxury:    "Luxury (4–5 Star)",
};

export const BUDGET_BUCKET_LABELS: Record<string, string> = {
  budget:    "Budget (< ₹1,500/night)",
  mid_range: "Mid-Range (₹1,500–5,000/night)",
  luxury:    "Luxury (> ₹5,000/night)",
};
