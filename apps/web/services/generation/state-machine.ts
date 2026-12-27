/**
 * Generation State Machine — Phase 9H-B.
 *
 * A deterministic, explicit state machine for the itinerary generation lifecycle.
 *
 * States:
 *   idle        — Not started, no stream
 *   connecting  — POST sent, waiting for first byte
 *   streaming   — Stream open, receiving chunks
 *   completed   — DoneChunk received, itinerary saved
 *   failed      — ErrorChunk received, or network/timeout error
 *   cancelled   — User cancelled (AbortController fired)
 *
 * Transitions:
 *   idle        → connecting   (startGeneration called)
 *   connecting  → streaming    (first chunk received)
 *   connecting  → failed       (connection error / HTTP error / timeout)
 *   connecting  → cancelled    (abort during connect)
 *   streaming   → completed    (DoneChunk received)
 *   streaming   → failed       (ErrorChunk / network drop)
 *   streaming   → cancelled    (abort during stream)
 *   completed   → idle         (reset)
 *   failed      → idle         (reset)
 *   cancelled   → idle         (reset)
 *
 * Illegal transitions are silently rejected (no-op, no throw).
 *
 * This module exports a pure state-machine value — no React, no Zustand.
 */

// ---------------------------------------------------------------------------
// State types
// ---------------------------------------------------------------------------

/** All possible states of the generation state machine. */
export type GenerationMachineState =
  | "idle"
  | "connecting"
  | "streaming"
  | "completed"
  | "failed"
  | "cancelled";

/** All possible transition events. */
export type GenerationEvent =
  | "START"       // idle → connecting
  | "CONNECTED"   // connecting → streaming
  | "DONE"        // streaming → completed
  | "FAIL"        // connecting|streaming → failed
  | "CANCEL"      // connecting|streaming → cancelled
  | "RESET";      // terminal → idle

// ---------------------------------------------------------------------------
// Transition table
// ---------------------------------------------------------------------------

/**
 * Legal transitions: [currentState][event] → nextState | null (illegal)
 */
const TRANSITIONS: Record<
  GenerationMachineState,
  Partial<Record<GenerationEvent, GenerationMachineState>>
> = {
  idle: {
    START: "connecting",
    RESET: "idle",
  },
  connecting: {
    CONNECTED: "streaming",
    FAIL: "failed",
    CANCEL: "cancelled",
    RESET: "idle",
  },
  streaming: {
    DONE: "completed",
    FAIL: "failed",
    CANCEL: "cancelled",
    RESET: "idle",
  },
  completed: {
    RESET: "idle",
    START: "connecting", // Allow re-generation from completed state
  },
  failed: {
    RESET: "idle",
    START: "connecting", // Allow retry from failed state
  },
  cancelled: {
    RESET: "idle",
    START: "connecting", // Allow restart from cancelled state
  },
};

// ---------------------------------------------------------------------------
// State machine functions
// ---------------------------------------------------------------------------

/**
 * Apply a transition event to the current state.
 *
 * @returns The next state if the transition is legal, or the current state
 *          unchanged if the transition is illegal (no-op).
 */
export function transition(
  current: GenerationMachineState,
  event: GenerationEvent,
): GenerationMachineState {
  const next = TRANSITIONS[current]?.[event];
  return next ?? current; // Illegal transition: stay in current state
}

/**
 * Check if a transition is legal without applying it.
 */
export function canTransition(
  current: GenerationMachineState,
  event: GenerationEvent,
): boolean {
  return TRANSITIONS[current]?.[event] !== undefined;
}

/**
 * Check if the state machine is in a terminal state (no ongoing stream).
 */
export function isTerminal(state: GenerationMachineState): boolean {
  return state === "completed" || state === "failed" || state === "cancelled";
}

/**
 * Check if the state machine is in an active (stream-involved) state.
 */
export function isActive(state: GenerationMachineState): boolean {
  return state === "connecting" || state === "streaming";
}

// ---------------------------------------------------------------------------
// Initial state
// ---------------------------------------------------------------------------

export const INITIAL_MACHINE_STATE: GenerationMachineState = "idle";
