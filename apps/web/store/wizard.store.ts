/**
 * wizard.store.ts — Trip planning wizard state.
 *
 * Persisted to sessionStorage so a page refresh within the same browser
 * tab restores the draft. sessionStorage is cleared automatically when the
 * tab is closed — no stale draft ever leaks into a future session.
 *
 * Architecture rules:
 *   - Only this store mutates wizard field data.
 *   - Components read via useWizard() hook, not this store directly.
 *   - Server state (trip_id after creation) stored here for handoff to generate page.
 *   - On 422 from createTrip, call reset() to clear createdTripId.
 */

import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";

import {
  MIN_DAILY_BUDGET_PER_PERSON,
  MAX_TOTAL_BUDGET,
  MIN_TRIP_DAYS,
  MAX_TRIP_DAYS,
  MIN_TRAVELERS,
  MAX_TRAVELERS,
  DEFAULT_CURRENCY,
} from "@/lib/types";

// ---------------------------------------------------------------------------
// Constants — sourced from @travel-planner/shared-types (single source of truth)
// ---------------------------------------------------------------------------

/** Wizard validation limits, derived from the shared-types constants package.
 *  Do NOT hardcode these values here — edit packages/shared-types/src/constants.ts instead.
 */
export const WIZARD_CONSTANTS = {
  MIN_DAILY_BUDGET_PER_PERSON,
  MAX_TOTAL_BUDGET,
  MIN_TRIP_DAYS,
  MAX_TRIP_DAYS,
  MIN_TRAVELERS,
  MAX_TRAVELERS,
  DEFAULT_CURRENCY,
} as const;

// ---------------------------------------------------------------------------
// Step definitions
// ---------------------------------------------------------------------------

export const WIZARD_STEP_COUNT = 6;

export type WizardStepIndex = 0 | 1 | 2 | 3 | 4 | 5;

export const WIZARD_STEPS = [
  { index: 0, id: "route",       label: "Route",       description: "Where are you going?" },
  { index: 1, id: "dates",       label: "Dates",       description: "When are you travelling?" },
  { index: 2, id: "travelers",   label: "Travelers",   description: "Who's coming along?" },
  { index: 3, id: "budget",      label: "Budget",      description: "What's your total budget?" },
  { index: 4, id: "preferences", label: "Preferences", description: "How do you like to travel?" },
  { index: 5, id: "review",      label: "Review",      description: "Confirm and generate" },
] as const;

// ---------------------------------------------------------------------------
// Preferences sub-state
// ---------------------------------------------------------------------------

export interface WizardPreferences {
  transport_modes: string[];         // At least 1 required (e.g. ["train", "flight"])
  accommodation_style: string;       // "hostel" | "budget" | "mid_range" | "boutique" | "luxury"
  dietary: string[];                 // [] means no restriction
  interests: string[];               // [] means AI picks popular
  pace: string;                      // "relaxed" | "moderate" | "packed"
  preferred_seat_class: string | null;
  mobility_notes: string | null;
}

// ---------------------------------------------------------------------------
// State shape
// ---------------------------------------------------------------------------

export interface WizardState {
  // Navigation
  currentStep: WizardStepIndex;
  completedSteps: number[];        // Array instead of Set for JSON serialisation

  // Step 1 — Route
  origin_city: string;
  destination_city: string;
  additional_destinations: string[];
  stop_days: number[];
  preferred_departure: string;

  // Step 2 — Dates
  departure_date: string | null;   // ISO date "YYYY-MM-DD"
  return_date: string | null;
  num_days: number | null;         // Derived from return_date; or explicit when return_date null

  // Step 3 — Travelers
  num_travelers: number;

  // Step 4 — Budget
  total_budget: number;
  currency: "INR";

  // Step 5 — Preferences
  preferences: WizardPreferences;

  // Server state (after POST /trips)
  createdTripId: string | null;
}

// ---------------------------------------------------------------------------
// Actions
// ---------------------------------------------------------------------------

export interface WizardActions {
  // Navigation
  setStep: (step: WizardStepIndex) => void;
  nextStep: () => void;
  prevStep: () => void;
  completeStep: (step: number) => void;

  // Route
  setRoute: (origin: string, destination: string, extra?: string[]) => void;
  setStopDays: (days:number[]) => void;
  setPreferredDeparture: (value:string) => void;

  // Dates
  setDates: (data: {
    departure_date: string | null;
    return_date: string | null;
    num_days: number | null;
  }) => void;

  // Travelers
  setTravelers: (num_travelers: number) => void;

  // Budget
  setBudget: (total_budget: number) => void;

  // Preferences — individual field updates
  setAccommodationStyle: (style: string) => void;
  setTransportModes: (modes: string[]) => void;
  toggleTransportMode: (mode: string) => void;
  setDietary: (dietary: string[]) => void;
  setInterests: (interests: string[]) => void;
  setPace: (pace: string) => void;
  setSeatClass: (cls: string | null) => void;
  setMobilityNotes: (notes: string | null) => void;

  // Server handoff
  setCreatedTripId: (id: string | null) => void;

  // Lifecycle
  reset: () => void;
}

// ---------------------------------------------------------------------------
// Initial state
// ---------------------------------------------------------------------------

const initialPreferences: WizardPreferences = {
  transport_modes: ["train"],
  accommodation_style: "mid_range",
  dietary: [],
  interests: [],
  pace: "moderate",
  preferred_seat_class: null,
  mobility_notes: null,
};

const initialState: WizardState = {
  currentStep: 0,
  completedSteps: [],
  origin_city: "",
  destination_city: "",
  additional_destinations: [],
  stop_days: [],
  preferred_departure: "08:00",
  departure_date: null,
  return_date: null,
  num_days: null,
  num_travelers: 1,
  total_budget: 25000,
  currency: "INR",
  preferences: initialPreferences,
  createdTripId: null,
};

// ---------------------------------------------------------------------------
// Store
// ---------------------------------------------------------------------------

export const useWizardStore = create<WizardState & WizardActions>()(
  persist(
    (set, get) => ({
      ...initialState,

      // ── Navigation ────────────────────────────────────────────────────
      setStep: (step) => set({ currentStep: step }),

      nextStep: () => {
        const { currentStep, completedSteps } = get();
        if (currentStep < WIZARD_STEP_COUNT - 1) {
          const next = (currentStep + 1) as WizardStepIndex;
          const updated = completedSteps.includes(currentStep)
            ? completedSteps
            : [...completedSteps, currentStep];
          set({ currentStep: next, completedSteps: updated });
        }
      },

      prevStep: () => {
        const { currentStep } = get();
        if (currentStep > 0) {
          set({ currentStep: (currentStep - 1) as WizardStepIndex });
        }
      },

      completeStep: (step) => {
        const { completedSteps } = get();
        if (!completedSteps.includes(step)) {
          set({ completedSteps: [...completedSteps, step] });
        }
      },

      // ── Route ─────────────────────────────────────────────────────────
      setRoute: (origin, destination, extra = []) =>
        set(s => ({ origin_city: origin, destination_city: destination, additional_destinations: extra,
          stop_days: s.additional_destinations.length === extra.length ? s.stop_days : [] })),
      setStopDays: stop_days => set({stop_days}),
      setPreferredDeparture: preferred_departure => set({preferred_departure}),

      // ── Dates ─────────────────────────────────────────────────────────
      setDates: ({ departure_date, return_date, num_days }) =>
        set({ departure_date, return_date, num_days }),

      // ── Travelers ─────────────────────────────────────────────────────
      setTravelers: (num_travelers) => set({ num_travelers }),

      // ── Budget ────────────────────────────────────────────────────────
      setBudget: (total_budget) => set({ total_budget }),

      // ── Preferences ───────────────────────────────────────────────────
      setAccommodationStyle: (style) =>
        set((s) => ({ preferences: { ...s.preferences, accommodation_style: style } })),

      setTransportModes: (modes) =>
        set((s) => ({ preferences: { ...s.preferences, transport_modes: modes } })),

      toggleTransportMode: (mode) =>
        set((s) => {
          const current = s.preferences.transport_modes;
          const modes = current.includes(mode)
            ? current.filter((m) => m !== mode)
            : [...current, mode];
          return { preferences: { ...s.preferences, transport_modes: modes } };
        }),

      setDietary: (dietary) =>
        set((s) => ({ preferences: { ...s.preferences, dietary } })),

      setInterests: (interests) =>
        set((s) => ({ preferences: { ...s.preferences, interests } })),

      setPace: (pace) =>
        set((s) => ({ preferences: { ...s.preferences, pace } })),

      setSeatClass: (cls) =>
        set((s) => ({ preferences: { ...s.preferences, preferred_seat_class: cls } })),

      setMobilityNotes: (notes) =>
        set((s) => ({ preferences: { ...s.preferences, mobility_notes: notes } })),

      // ── Server handoff ────────────────────────────────────────────────
      setCreatedTripId: (id) => set({ createdTripId: id }),

      // ── Lifecycle ─────────────────────────────────────────────────────
      reset: () => set({ ...initialState }),
    }),
    {
      name: "voyage-wizard-draft",
      storage: createJSONStorage(() =>
        typeof window !== "undefined" ? sessionStorage : localStorage
      ),
      // Only persist the field data — not server-derived transient state
      partialize: (state) => ({
        currentStep:      state.currentStep,
        completedSteps:   state.completedSteps,
        origin_city:      state.origin_city,
        destination_city: state.destination_city,
        additional_destinations: state.additional_destinations,
        stop_days: state.stop_days,
        preferred_departure: state.preferred_departure,
        departure_date:   state.departure_date,
        return_date:      state.return_date,
        num_days:         state.num_days,
        num_travelers:    state.num_travelers,
        total_budget:     state.total_budget,
        currency:         state.currency,
        preferences:      state.preferences,
        // Note: createdTripId is intentionally NOT persisted
      }),
    }
  )
);
