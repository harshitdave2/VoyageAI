/**
 * Client-side validation helpers.
 *
 * Pure functions that mirror the backend Pydantic validators.
 * Used for immediate UI feedback before the API call is made.
 *
 * Rules:
 *   - No external dependencies (no Zod, no Yup)
 *   - Mirror the Python validation messages exactly
 *   - All functions return ValidationResult for composable error collection
 *
 * Note: These are NOT a replacement for server-side validation.
 * The backend always validates. These are for UX only.
 */

import {
  MIN_DAILY_BUDGET_PER_PERSON,
  MIN_TRAVELERS,
  MAX_TRAVELERS,
  MIN_TRIP_DAYS,
  MAX_TRIP_DAYS,
  SUPPORTED_CURRENCIES,
} from "./constants";

import type { DietaryPreference } from "./enums";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface ValidationResult {
  valid: boolean;
  errors: string[];
}

const pass = (): ValidationResult => ({ valid: true, errors: [] });
const fail = (...errors: string[]): ValidationResult => ({ valid: false, errors });

export function merge(...results: ValidationResult[]): ValidationResult {
  const errors = results.flatMap((r) => r.errors);
  return { valid: errors.length === 0, errors };
}

// ---------------------------------------------------------------------------
// Individual validators
// ---------------------------------------------------------------------------

export function validateOriginDestination(
  origin: string,
  destination: string,
): ValidationResult {
  const errors: string[] = [];
  if (!origin || origin.trim().length < 2) {
    errors.push("Origin city is required (minimum 2 characters).");
  }
  if (!destination || destination.trim().length < 2) {
    errors.push("Destination city is required (minimum 2 characters).");
  }
  if (
    origin &&
    destination &&
    origin.trim().toLowerCase() === destination.trim().toLowerCase()
  ) {
    errors.push("Origin and destination cities cannot be the same.");
  }
  return errors.length === 0 ? pass() : fail(...errors);
}

export function validateDepartureDate(departureDateStr: string): ValidationResult {
  if (!departureDateStr) {
    return fail("Departure date is required.");
  }
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const departure = new Date(departureDateStr);
  if (isNaN(departure.getTime())) {
    return fail("Departure date is not a valid date.");
  }
  if (departure < today) {
    return fail(`Departure date cannot be in the past. Today is ${today.toLocaleDateString("en-IN")}.`);
  }
  return pass();
}

export function validateReturnDate(
  departureDateStr: string,
  returnDateStr: string | null | undefined,
): ValidationResult {
  if (!returnDateStr) return pass(); // Optional
  const departure = new Date(departureDateStr);
  const returnDate = new Date(returnDateStr);
  if (returnDate <= departure) {
    return fail("Return date must be after departure date.");
  }
  const diffDays = Math.round(
    (returnDate.getTime() - departure.getTime()) / (1000 * 60 * 60 * 24),
  );
  if (diffDays > MAX_TRIP_DAYS) {
    return fail(
      `Trip duration (${diffDays} days) exceeds the maximum allowed ${MAX_TRIP_DAYS} days.`,
    );
  }
  return pass();
}

export function validateNumDays(numDays: number): ValidationResult {
  if (numDays < MIN_TRIP_DAYS || numDays > MAX_TRIP_DAYS) {
    return fail(`Trip duration must be between ${MIN_TRIP_DAYS} and ${MAX_TRIP_DAYS} days.`);
  }
  return pass();
}

export function validateBudget(
  totalBudget: number | string,
  numDays: number,
  numTravelers: number,
): ValidationResult {
  const budget = Number(totalBudget);
  if (isNaN(budget) || budget <= 0) {
    return fail("Budget must be a positive number.");
  }
  const minRequired = MIN_DAILY_BUDGET_PER_PERSON * numDays * numTravelers;
  if (budget < minRequired) {
    return fail(
      `Budget ₹${budget.toLocaleString("en-IN")} is insufficient for ` +
      `${numDays} day(s) × ${numTravelers} traveler(s). ` +
      `Minimum required: ₹${minRequired.toLocaleString("en-IN")}.`,
    );
  }
  return pass();
}

export function validateNumTravelers(n: number): ValidationResult {
  if (n < MIN_TRAVELERS || n > MAX_TRAVELERS) {
    return fail(`Number of travelers must be between ${MIN_TRAVELERS} and ${MAX_TRAVELERS}.`);
  }
  return pass();
}

export function validateTransportModes(modes: string[]): ValidationResult {
  if (!modes || modes.length === 0) {
    return fail("At least one transport mode must be selected.");
  }
  return pass();
}

// Incompatible dietary combinations (mirrors Python _INCOMPATIBLE_PAIRS)
const DIETARY_INCOMPATIBLE_PAIRS: [string, string][] = [
  ["vegan", "non_vegetarian"],
  ["jain", "non_vegetarian"],
  ["vegetarian", "non_vegetarian"],
];

export function validateDietaryPreferences(
  prefs: DietaryPreference[],
): ValidationResult {
  const prefSet = new Set(prefs);
  for (const [a, b] of DIETARY_INCOMPATIBLE_PAIRS) {
    if (prefSet.has(a as DietaryPreference) && prefSet.has(b as DietaryPreference)) {
      return fail(`Contradictory dietary preferences: ${a} + ${b} cannot both apply.`);
    }
  }
  return pass();
}

export function validateCurrency(currency: string): ValidationResult {
  if (!SUPPORTED_CURRENCIES.includes(currency as "INR")) {
    return fail(`Unsupported currency '${currency}'. Supported: ${SUPPORTED_CURRENCIES.join(", ")}.`);
  }
  return pass();
}

// ---------------------------------------------------------------------------
// Full trip request validator (composite)
// ---------------------------------------------------------------------------

export interface TripFormValues {
  origin_city: string;
  destination_city: string;
  departure_date: string;
  return_date?: string | null;
  num_days: number;
  total_budget: number | string;
  currency: string;
  num_travelers: number;
  transport_modes: string[];
  dietary: DietaryPreference[];
}

export function validateTripForm(values: TripFormValues): ValidationResult {
  return merge(
    validateOriginDestination(values.origin_city, values.destination_city),
    validateDepartureDate(values.departure_date),
    validateReturnDate(values.departure_date, values.return_date),
    validateNumDays(values.num_days),
    validateBudget(values.total_budget, values.num_days, values.num_travelers),
    validateNumTravelers(values.num_travelers),
    validateTransportModes(values.transport_modes),
    validateDietaryPreferences(values.dietary),
    validateCurrency(values.currency),
  );
}
