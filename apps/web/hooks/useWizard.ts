/**
 * useWizard — Trip planning wizard navigation hook.
 *
 * This is the primary interface for wizard components.
 * Components must NOT import from wizard.store directly — use this hook.
 *
 * Exposes:
 *   - Full WizardState (all field data)
 *   - Navigation helpers (goToStep, nextStep, prevStep)
 *   - Completion helpers (isStepComplete, isStepAccessible)
 *   - Budget feasibility helper (minBudget, budgetError)
 *   - Dirty state: hasDraft (non-default data exists in any step)
 *
 * Usage:
 *   const { currentStep, origin_city, nextStep, isStepComplete } = useWizard();
 */

"use client";

import { useCallback, useMemo } from "react";
import {
  useWizardStore,
  WIZARD_CONSTANTS,
  WIZARD_STEP_COUNT,
  type WizardStepIndex,
} from "@/store";

// ---------------------------------------------------------------------------
// Return type
// ---------------------------------------------------------------------------

export interface UseWizardReturn {
  // ── State ──────────────────────────────────────────────────────────────
  currentStep: WizardStepIndex;
  completedSteps: number[];
  origin_city: string;
  destination_city: string;
  additional_destinations?: string[];
  stop_days?: number[];
  preferred_departure?: string;
  departure_date: string | null;
  return_date: string | null;
  num_days: number | null;
  num_travelers: number;
  total_budget: number;
  currency: "INR";
  preferences: {
    transport_modes: string[];
    accommodation_style: string;
    dietary: string[];
    interests: string[];
    pace: string;
    preferred_seat_class: string | null;
    mobility_notes: string | null;
  };
  createdTripId: string | null;

  // ── Navigation ─────────────────────────────────────────────────────────
  goToStep: (step: WizardStepIndex) => void;
  nextStep: () => void;
  prevStep: () => void;

  // ── Step state helpers ──────────────────────────────────────────────────
  isStepComplete: (step: number) => boolean;
  /** A step is accessible if all previous steps are complete, or it was already visited. */
  isStepAccessible: (step: number) => boolean;

  // ── Computed budget helpers ─────────────────────────────────────────────
  /** Minimum viable budget: ₹500 × num_days × num_travelers. null when dates not set. */
  minBudget: number | null;
  /** Error message when current budget is below the minimum. null when OK. */
  budgetError: string | null;

  // ── Draft helpers ───────────────────────────────────────────────────────
  /** True when any step has non-default data — used to show "continue draft" banner. */
  hasDraft: boolean;

  // ── Actions ─────────────────────────────────────────────────────────────
  setRoute: (origin: string, destination: string) => void;
  setDates: (data: {
    departure_date: string | null;
    return_date: string | null;
    num_days: number | null;
  }) => void;
  setTravelers: (n: number) => void;
  setBudget: (amount: number) => void;
  setAccommodationStyle: (style: string) => void;
  setTransportModes: (modes: string[]) => void;
  toggleTransportMode: (mode: string) => void;
  setDietary: (dietary: string[]) => void;
  setInterests: (interests: string[]) => void;
  setPace: (pace: string) => void;
  setSeatClass: (cls: string | null) => void;
  setMobilityNotes: (notes: string | null) => void;
  setCreatedTripId: (id: string | null) => void;
  completeStep: (step: number) => void;
  reset: () => void;
}

// ---------------------------------------------------------------------------
// Hook
// ---------------------------------------------------------------------------

export function useWizard(): UseWizardReturn {
  const currentStep = useWizardStore(s => s.currentStep);
  const completedSteps = useWizardStore(s => s.completedSteps);
  const origin_city = useWizardStore(s => s.origin_city);
  const additional_destinations = useWizardStore(s => s.additional_destinations);
  const stop_days = useWizardStore(s => s.stop_days);
  const preferred_departure = useWizardStore(s => s.preferred_departure);
  const destination_city = useWizardStore(s => s.destination_city);
  const departure_date = useWizardStore(s => s.departure_date);
  const return_date = useWizardStore(s => s.return_date);
  const num_days = useWizardStore(s => s.num_days);
  const num_travelers = useWizardStore(s => s.num_travelers);
  const total_budget = useWizardStore(s => s.total_budget);
  const currency = useWizardStore(s => s.currency);
  const preferences = useWizardStore(s => s.preferences);
  const createdTripId = useWizardStore(s => s.createdTripId);

  const setStep = useWizardStore(s => s.setStep);
  const nextStep = useWizardStore(s => s.nextStep);
  const prevStep = useWizardStore(s => s.prevStep);
  const setRoute = useWizardStore(s => s.setRoute);
  const setDates = useWizardStore(s => s.setDates);
  const setTravelers = useWizardStore(s => s.setTravelers);
  const setBudget = useWizardStore(s => s.setBudget);
  const setAccommodationStyle = useWizardStore(s => s.setAccommodationStyle);
  const setTransportModes = useWizardStore(s => s.setTransportModes);
  const toggleTransportMode = useWizardStore(s => s.toggleTransportMode);
  const setDietary = useWizardStore(s => s.setDietary);
  const setInterests = useWizardStore(s => s.setInterests);
  const setPace = useWizardStore(s => s.setPace);
  const setSeatClass = useWizardStore(s => s.setSeatClass);
  const setMobilityNotes = useWizardStore(s => s.setMobilityNotes);
  const setCreatedTripId = useWizardStore(s => s.setCreatedTripId);
  const completeStep = useWizardStore(s => s.completeStep);
  const reset = useWizardStore(s => s.reset);

  // ── Min budget ────────────────────────────────────────────────────────
  const minBudget = useMemo<number | null>(() => {
    if (!num_days) return null;
    return WIZARD_CONSTANTS.MIN_DAILY_BUDGET_PER_PERSON * num_days * num_travelers;
  }, [num_days, num_travelers]);

  const budgetError = useMemo<string | null>(() => {
    if (!minBudget) return null;
    if (total_budget < minBudget) {
      return `Minimum budget for ${num_days} day${num_days === 1 ? "" : "s"} × ${num_travelers} traveler${num_travelers === 1 ? "" : "s"} is ₹${minBudget.toLocaleString("en-IN")}`;
    }
    return null;
  }, [minBudget, total_budget, num_days, num_travelers]);

  // ── Draft detection ───────────────────────────────────────────────────
  const hasDraft = useMemo(
    () =>
      origin_city.trim() !== "" ||
      destination_city.trim() !== "" ||
      departure_date !== null ||
      total_budget !== 25000 ||
      num_travelers !== 1,
    [
      origin_city,
      destination_city,
      departure_date,
      total_budget,
      num_travelers,
    ]
  );

  // ── Navigation ────────────────────────────────────────────────────────
  const goToStep = useCallback(
    (step: WizardStepIndex) => {
      setStep(step);
    },
    [setStep]
  );

  // ── Step state helpers ─────────────────────────────────────────────────
  const isStepComplete = useCallback(
    (step: number) => completedSteps.includes(step),
    [completedSteps]
  );

  const isStepAccessible = useCallback(
    (step: number) => {
      if (step === 0) return true;
      // A step is accessible if every step before it is complete
      for (let i = 0; i < step; i++) {
        if (!completedSteps.includes(i)) return false;
      }
      return true;
    },
    [completedSteps]
  );

  return {
    // State
    currentStep,
    completedSteps,
    origin_city,
    destination_city,
    additional_destinations, stop_days, preferred_departure,
    departure_date,
    return_date,
    num_days,
    num_travelers,
    total_budget,
    currency,
    preferences,
    createdTripId,

    // Navigation
    goToStep,
    nextStep,
    prevStep,

    // Step state
    isStepComplete,
    isStepAccessible,

    // Budget helpers
    minBudget,
    budgetError,

    // Draft
    hasDraft,

    // Actions
    setRoute,
    setDates,
    setTravelers,
    setBudget,
    setAccommodationStyle,
    setTransportModes,
    toggleTransportMode,
    setDietary,
    setInterests,
    setPace,
    setSeatClass,
    setMobilityNotes,
    setCreatedTripId,
    completeStep,
    reset,
  };
}
