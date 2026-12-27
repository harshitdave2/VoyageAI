/**
 * useWizardSubmit — Trip creation and generation submission hook.
 *
 * Handles the complete handoff from wizard state → backend:
 *   1. Full cross-step validation
 *   2. POST /api/v1/trips  →  trip_id
 *   3. POST /api/v1/generate  →  SSE stream initiated
 *   4. Navigate to /trips/{trip_id}/generate
 *
 * Error handling:
 *   - 422 (validation): maps field errors back to step index, returns them
 *   - 409 (conflict): trip already generating — navigate to generate page
 *   - Network/5xx: returns error message for RetryState display
 *
 * Usage:
 *   const { submit, isSubmitting, submitError, fieldErrors } = useWizardSubmit();
 */

"use client";

import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useWizard } from "./useWizard";
import { cityName, needsCity } from "@/lib/route";
import type { TravelerPreferences } from "@/lib/types";
import { isApiError } from "@/lib/api";

import { useCreateTrip } from "./useTrip";
import type { CreateTripResponse } from "@/services/trip.service";
import { WIZARD_CONSTANTS } from "@/store";
import type { WizardStepIndex } from "@/store";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

/** Field-level errors keyed by wizard field name. */
export type WizardFieldErrors = Record<string, string>;

/** Which step has the first error (for auto-navigation on submit). */
export type StepWithErrors = WizardStepIndex | null;

export interface SubmitResult {
  success: boolean;
  tripId?: string;
  /** Step to navigate back to if there are validation errors. */
  errorStep?: WizardStepIndex;
  fieldErrors?: WizardFieldErrors;
  errorMessage?: string;
}


// ---------------------------------------------------------------------------
// Backend request builder
// ---------------------------------------------------------------------------

/** Build the CreateTripRequest body from current wizard state. */
function buildTripPayload(wizard: ReturnType<typeof useWizard>) {
  return {
    origin_city: wizard.origin_city.trim(),
    destination_city: wizard.destination_city.trim(),
    additional_destinations: wizard.additional_destinations?.map(c=>c.trim()),
    stop_days: wizard.stop_days,
    preferred_departure: wizard.preferred_departure,
    departure_date: wizard.departure_date as string, // validated
    return_date: wizard.return_date,
    num_days: wizard.num_days as number, // validated
    total_budget: wizard.total_budget.toString(),
    currency: wizard.currency,
    num_travelers: wizard.num_travelers,
    preferences: {
      transport_modes: wizard.preferences.transport_modes,
      accommodation_style: wizard.preferences.accommodation_style,
      dietary: wizard.preferences.dietary,
      interests: wizard.preferences.interests,
      pace: wizard.preferences.pace,
      preferred_seat_class: wizard.preferences.preferred_seat_class ?? undefined,
      mobility_notes: wizard.preferences.mobility_notes ?? undefined,
    } as unknown as TravelerPreferences,
  };
}

// ---------------------------------------------------------------------------
// Client-side cross-step validation
// ---------------------------------------------------------------------------

/** Returns { errorStep, fieldErrors } where step is the first wizard step with errors. */
export function validateWizardState(wizard: ReturnType<typeof useWizard>): {
  errorStep: WizardStepIndex | null;
  fieldErrors: WizardFieldErrors;
} {
  const fieldErrors: WizardFieldErrors = {};
  let errorStep: WizardStepIndex | null = null;

  const mark = (step: WizardStepIndex, field: string, message: string) => {
    fieldErrors[field] = message;
    if (errorStep === null) errorStep = step;
  };

  // ── Step 0 — Route ──────────────────────────────────────────────────
  const extra = wizard.additional_destinations ?? [];
  const route = [wizard.origin_city, wizard.destination_city, ...extra];
  if (route.some((city, i) => needsCity(city) || (i > 0 && cityName(city) === cityName(route[i - 1])) || (i > 1 && city.trim().length < 2)))
    mark(0, "additional_destinations", "Enter a different city for each consecutive stop");
  if (extra.length && ((wizard.num_days??0)<extra.length+1 || (wizard.stop_days?.length && (wizard.stop_days.length!==extra.length+1 || wizard.stop_days.reduce((sum,n)=>sum+n,0)!==wizard.num_days))))
    mark(1,"num_days","Allocate at least one day to every stop");
  if (!wizard.origin_city.trim()) {
    mark(0, "origin_city", "Origin city is required");
  }
  if (!wizard.destination_city.trim()) {
    mark(0, "destination_city", "Destination city is required");
  }
  if (
    wizard.origin_city.trim() &&
    wizard.destination_city.trim() &&
    wizard.origin_city.trim().toLowerCase() === wizard.destination_city.trim().toLowerCase()
  ) {
    mark(0, "destination_city", "Origin and destination cannot be the same");
  }

  // ── Step 1 — Dates ──────────────────────────────────────────────────
  if (!wizard.departure_date) {
    mark(1, "departure_date", "Departure date is required");
  } else {
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const dep = new Date(wizard.departure_date);
    if (dep < today) {
      mark(1, "departure_date", "Departure date cannot be in the past");
    }
  }
  if (wizard.departure_date && wizard.return_date) {
    if (new Date(wizard.return_date) <= new Date(wizard.departure_date)) {
      mark(1, "return_date", "Return date must be after departure date");
    }
  }
  if (!wizard.return_date && !wizard.num_days) {
    mark(1, "num_days", "Please select number of days or a return date");
  }
  if (wizard.num_days && (wizard.num_days < 1 || wizard.num_days > WIZARD_CONSTANTS.MAX_TRIP_DAYS)) {
    mark(1, "num_days", `Trip must be between 1 and ${WIZARD_CONSTANTS.MAX_TRIP_DAYS} days`);
  }

  // ── Step 2 — Travelers ──────────────────────────────────────────────
  if (wizard.num_travelers < WIZARD_CONSTANTS.MIN_TRAVELERS || wizard.num_travelers > WIZARD_CONSTANTS.MAX_TRAVELERS) {
    mark(2, "num_travelers", `Must be between ${WIZARD_CONSTANTS.MIN_TRAVELERS} and ${WIZARD_CONSTANTS.MAX_TRAVELERS} travelers`);
  }

  // ── Step 3 — Budget ─────────────────────────────────────────────────
  if (wizard.total_budget <= 0) {
    mark(3, "total_budget", "Budget must be greater than zero");
  } else if (wizard.minBudget && wizard.total_budget < wizard.minBudget) {
    mark(
      3,
      "total_budget",
      `Minimum budget is ₹${wizard.minBudget.toLocaleString("en-IN")} for ${wizard.num_days} day${wizard.num_days === 1 ? "" : "s"} × ${wizard.num_travelers} traveler${wizard.num_travelers === 1 ? "" : "s"}`
    );
  }

  // ── Step 4 — Preferences ────────────────────────────────────────────
  if (wizard.preferences.transport_modes.length === 0) {
    mark(4, "transport_modes", "Select at least one transport mode");
  }
  // Dietary contradiction check (mirrors backend incompatible pairs)
  const INCOMPATIBLE_PAIRS = [
    ["vegan", "non_vegetarian"],
    ["jain", "non_vegetarian"],
    ["vegetarian", "non_vegetarian"],
  ];
  const dietSet = new Set(wizard.preferences.dietary);
  for (const [a, b] of INCOMPATIBLE_PAIRS) {
    if (dietSet.has(a) && dietSet.has(b)) {
      mark(4, "dietary", `Contradictory dietary choices: ${a} and ${b} cannot both apply`);
      break;
    }
  }
  if (wizard.preferences.mobility_notes && wizard.preferences.mobility_notes.length > 500) {
    mark(4, "mobility_notes", "Mobility notes must be 500 characters or fewer");
  }

  return { errorStep, fieldErrors };
}

// ---------------------------------------------------------------------------
// Map 422 field path → wizard step index
// ---------------------------------------------------------------------------

const FIELD_STEP_MAP: Record<string, WizardStepIndex> = {
  origin_city: 0,
  destination_city: 0,
  additional_destinations: 0, stop_days: 1, preferred_departure: 4,
  departure_date: 1,
  return_date: 1,
  num_days: 1,
  num_travelers: 2,
  total_budget: 3,
  currency: 3,
  "preferences.transport_modes": 4,
  "preferences.accommodation_style": 4,
  "preferences.dietary": 4,
  "preferences.interests": 4,
  "preferences.pace": 4,
  "preferences.preferred_seat_class": 4,
  "preferences.mobility_notes": 4,
};

function fieldToStep(fieldPath: string): WizardStepIndex {
  return FIELD_STEP_MAP[fieldPath] ?? 0;
}

// ---------------------------------------------------------------------------
// Hook
// ---------------------------------------------------------------------------

export interface UseWizardSubmitReturn {
  submit: () => Promise<void>;
  isSubmitting: boolean;
  submitError: string | null;
  fieldErrors: WizardFieldErrors;
  /** Step to navigate to when errors exist after a submit attempt. */
  errorStep: WizardStepIndex | null;
  clearErrors: () => void;
}

export function useWizardSubmit(): UseWizardSubmitReturn {
  const router = useRouter();
  const wizard = useWizard();

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<WizardFieldErrors>({});
  const [errorStep, setErrorStep] = useState<WizardStepIndex | null>(null);

  const { mutateAsync: createTripMutation } = useCreateTrip();

  const clearErrors = useCallback(() => {
    setSubmitError(null);
    setFieldErrors({});
    setErrorStep(null);
  }, []);

  const submit = useCallback(async () => {
    clearErrors();

    // 1. Client-side cross-step validation
    const { errorStep: validationErrorStep, fieldErrors: validationErrors } =
      validateWizardState(wizard);

    if (validationErrorStep !== null) {
      setFieldErrors(validationErrors);
      setErrorStep(validationErrorStep);
      wizard.goToStep(validationErrorStep);
      return;
    }

    setIsSubmitting(true);

    try {
      const payload = buildTripPayload(wizard);

      // 2. Create trip using React Query mutation
      const tripResponse: CreateTripResponse = await createTripMutation(payload);

      const tripId = tripResponse.trip_id;
      wizard.reset();
      wizard.setCreatedTripId(tripId);

      // 3. Navigate to the streaming view.
      router.push(`/trips/${tripId}/generate`);
    } catch (err) {
      const isApiErr = isApiError(err);
      const isAxiosErr =
        typeof err === "object" &&
        err !== null &&
        "isAxiosError" in err &&
        (err as any).isAxiosError === true;


      if (isApiErr) {
        if ((err as any).status === 422 && (err as any).hasFieldErrors) {
          // Map 422 field errors back to wizard steps
          const remoteErrors = (err as any).getFieldErrors();
          const mappedErrors: WizardFieldErrors = {};
          let firstStep: WizardStepIndex | null = null;

          for (const [field, message] of Object.entries(remoteErrors)) {
            mappedErrors[field] = message as string;
            const step = fieldToStep(field);
            if (firstStep === null || step < firstStep) {
              firstStep = step;
            }
          }

          setFieldErrors(mappedErrors);
          setErrorStep(firstStep);
          if (firstStep !== null) wizard.goToStep(firstStep);
        } else {
          setSubmitError((err as any).message ?? "Something went wrong. Please try again.");
        }
      } else {
        setSubmitError("Network error. Please check your connection and try again.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }, [wizard, router, clearErrors, createTripMutation]);

  return {
    submit,
    isSubmitting,
    submitError,
    fieldErrors,
    errorStep,
    clearErrors,
  };
}
