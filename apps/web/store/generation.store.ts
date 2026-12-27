/**
 * generation.store.ts — Zustand store for itinerary generation state.
 *
 * Phase 9H-B: Connects the generation state machine with Zustand.
 *
 * Responsibilities:
 *   - Store connection state (via GenerationMachineState)
 *   - Store progress percentage (0–100)
 *   - Store received SSE events in order
 *   - Store generated day plans (keyed by day number)
 *   - Store completion (itineraryId when done)
 *   - Store errors
 *
 * Architecture rules:
 *   - No duplicated state — progress is derived from status chunks
 *   - State transitions go through the state machine (no direct state writes)
 *   - Business logic stays in the service layer — store is data only
 *   - Not persisted — generation state is transient (per-session)
 *
 * Usage:
 *   import { useGenerationStore } from "@/store";
 *   const { machineState, progress, events } = useGenerationStore();
 */

import { create } from "zustand";
import type { ItineraryChunk, DayChunk, DoneChunk, ErrorChunk } from "@/lib/types";
import {
  type GenerationMachineState,
  INITIAL_MACHINE_STATE,
  transition,
  type GenerationEvent,
} from "@/services/generation/state-machine";

// ---------------------------------------------------------------------------
// State shape
// ---------------------------------------------------------------------------

export interface GenerationState {
  /** Current state machine state. */
  machineState: GenerationMachineState;

  /** Current progress percentage (0–100). Derived from status chunks. */
  progress: number;

  /** All received SSE events in order. */
  events: ItineraryChunk[];

  /**
   * Generated day plans, keyed by day number.
   * Populated as DayChunk events arrive.
   */
  days: Map<number, DayChunk>;

  /**
   * The completed itinerary ID.
   * Set when machineState === "completed".
   */
  itineraryId: string | null;

  /**
   * The completed trip ID.
   * Set when machineState === "completed".
   */
  tripId: string | null;

  /**
   * Human-readable error message.
   * Set when machineState === "failed".
   */
  errorMessage: string | null;

  /**
   * Machine-readable error code from the backend ErrorChunk.
   * Set when machineState === "failed" due to ErrorChunk.
   */
  errorCode: string | null;

  /**
   * The step label of the current status message.
   * Last status chunk message. Useful for UI display.
   */
  currentStep: string | null;
}

// ---------------------------------------------------------------------------
// Actions
// ---------------------------------------------------------------------------

export interface GenerationActions {
  /**
   * Apply a state machine event and advance the state.
   * Illegal transitions are silently ignored.
   */
  applyEvent(event: GenerationEvent): void;

  /** Record an incoming SSE chunk and update derived state. */
  receiveChunk(chunk: ItineraryChunk): void;

  /** Record a successful completion. */
  recordDone(done: DoneChunk): void;

  /** Record a failure with error details. */
  recordFailure(message: string, code?: string): void;

  /** Reset to idle — clears all state. */
  reset(): void;
}

// ---------------------------------------------------------------------------
// Initial state
// ---------------------------------------------------------------------------

const initialState: GenerationState = {
  machineState: INITIAL_MACHINE_STATE,
  progress: 0,
  events: [],
  days: new Map(),
  itineraryId: null,
  tripId: null,
  errorMessage: null,
  errorCode: null,
  currentStep: null,
};

// ---------------------------------------------------------------------------
// Store
// ---------------------------------------------------------------------------

export const useGenerationStore = create<GenerationState & GenerationActions>()(
  (set, get) => ({
    ...initialState,

    applyEvent(event: GenerationEvent) {
      const { machineState } = get();
      const next = transition(machineState, event);
      if (next !== machineState) {
        set({ machineState: next });
      }
    },

    receiveChunk(chunk: ItineraryChunk) {
      set((state) => {
        const newEvents = [...state.events, chunk];
        let progress = state.progress;
        let days = state.days;
        let currentStep = state.currentStep;

        switch (chunk.type) {
          case "status":
            progress = Math.round((chunk.step / chunk.total_steps) * 100);
            currentStep = chunk.message;
            break;
          case "day": {
            // Store day plan — create new Map to trigger reactivity
            const newDays = new Map(state.days);
            newDays.set(chunk.day, chunk);
            days = newDays;
            break;
          }
          // Other chunk types (explanation, transport, budget) don't update
          // derived state — just stored in events array.
        }

        return { events: newEvents, progress, days, currentStep };
      });
    },

    recordDone(done: DoneChunk) {
      set({
        itineraryId: done.itinerary_id,
        tripId: done.trip_id,
        progress: 100,
      });
      get().applyEvent("DONE");
    },

    recordFailure(message: string, code?: string) {
      set({
        errorMessage: message,
        errorCode: code ?? null,
      });
      get().applyEvent("FAIL");
    },

    reset() {
      set({
        ...initialState,
        // Create a fresh Map (Maps are not cloneable via spread from const)
        days: new Map(),
      });
    },
  }),
);

// ---------------------------------------------------------------------------
// Selector helpers (memoization-friendly)
// ---------------------------------------------------------------------------

let cachedDaysMap: Map<number, DayChunk> | null = null;
let cachedDaysArray: DayChunk[] = [];

/** Derive a sorted array of DayChunk values from the days Map. */
export function selectDaysArray(state: GenerationState): DayChunk[] {
  if (state.days === cachedDaysMap) {
    return cachedDaysArray;
  }
  cachedDaysMap = state.days;
  cachedDaysArray = Array.from(state.days.values()).sort((a, b) => a.day - b.day);
  return cachedDaysArray;
}

/** Derive the last ErrorChunk received, if any. */
export function selectLastError(state: GenerationState): ErrorChunk | undefined {
  const errors = state.events.filter(
    (e): e is ErrorChunk => e.type === "error",
  );
  return errors[errors.length - 1];
}
