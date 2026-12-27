/**
 * useGeneration — itinerary generation stream hook (Phase 9H-B).
 *
 * Wires together:
 *   - GenerationStreamService (fetch + ReadableStream SSE)
 *   - useGenerationStore (Zustand state)
 *   - Generation state machine (deterministic transitions)
 *
 * This hook is the ONLY place in the application that touches the
 * streaming service. Components read state from this hook only.
 *
 * State machine (proven from Phase 9H-B):
 *   idle → connecting → streaming → completed
 *                    ↘ failed
 *                    ↘ cancelled
 *   streaming        → failed
 *   streaming        → cancelled
 *   terminal         → idle (reset)
 *
 * Usage:
 *   const { status, progress, events, currentStep, error, completed, start, cancel, reset } =
 *     useGeneration(tripId);
 *
 *   if (status === "streaming") { renderProgressBar(progress); }
 *   if (status === "completed") { router.push(buildItineraryPath(tripId, itineraryId!)); }
 *
 * Cleanup:
 *   Calling cancel() or component unmount cancels the stream via AbortController.
 *   The cleanup ref ensures no state updates after unmount.
 */

"use client";

import { useCallback, useEffect, useRef } from "react";
import type { ItineraryChunk, DoneChunk, ErrorChunk } from "@/lib/types";
import { useGenerationStore } from "@/store/generation.store";
import { generationStreamService } from "@/services/generation/generation-stream.service";
import type { StreamSubscription } from "@/services/generation.service";

// ---------------------------------------------------------------------------
// Re-export types from the stub for backward compatibility
// ---------------------------------------------------------------------------

export type GenerationState =
  | "idle"
  | "starting"    // Alias for "connecting" — backwards compat with Phase 9A
  | "streaming"
  | "completed"
  | "failed"
  | "cancelled";

export interface GenerationStatus {
  /** Current generation state. "starting" maps to "connecting" internally. */
  state: GenerationState;
  /** Received SSE chunks in order. */
  chunks: ItineraryChunk[];
  /** Current progress percentage (0–100), derived from StatusChunks. */
  progress: number;
  /** The completed itinerary ID, set when state === "completed". */
  itineraryId: string | null;
  /** Human-readable error message, set when state === "failed". */
  errorMessage: string | null;
}

export interface UseGenerationReturn extends GenerationStatus {
  /** Start generation for this trip. */
  start: () => void;
  /** Cancel an in-progress generation and close the stream. */
  cancel: () => void;
  /** Reset back to idle state. */
  reset: () => void;
  /** Current step label (e.g., "Analyzing trip"). Null when not streaming. */
  currentStep: string | null;
  /** True when state === "completed". Convenience boolean. */
  completed: boolean;
  /** True when stream is in connecting or streaming state. */
  isActive: boolean;
  /** The itinerary ID after completion. Alias for itineraryId. */
  itineraryId: string | null;
}

/**
 * Manages the full lifecycle of itinerary generation for a trip.
 *
 * Phase 9H-B: Real implementation — wires GenerationStreamService to the
 * Zustand store via this hook. All SSE events are dispatched to the store
 * and derived state is exposed to components via the returned object.
 *
 * @param tripId - The UUID of the trip to generate an itinerary for.
 */
export function useGeneration(tripId: string): UseGenerationReturn {
  // Pull state from the Zustand store
  const machineState = useGenerationStore((s) => s.machineState);
  const progress = useGenerationStore((s) => s.progress);
  const events = useGenerationStore((s) => s.events);
  const itineraryId = useGenerationStore((s) => s.itineraryId);
  const errorMessage = useGenerationStore((s) => s.errorMessage);
  const currentStep = useGenerationStore((s) => s.currentStep);

  // Store action references
  const applyEvent = useGenerationStore((s) => s.applyEvent);
  const receiveChunk = useGenerationStore((s) => s.receiveChunk);
  const recordDone = useGenerationStore((s) => s.recordDone);
  const recordFailure = useGenerationStore((s) => s.recordFailure);
  const storeReset = useGenerationStore((s) => s.reset);

  // Ref to the active stream subscription (for cancel/cleanup)
  const subscriptionRef = useRef<StreamSubscription | null>(null);

  // Unmount guard — prevents state updates after component unmounts
  const mountedRef = useRef(true);

  // ---------------------------------------------------------------------------
  // Strict Mode-safe cleanup
  //
  // React Strict Mode in development intentionally unmounts and remounts every
  // component to detect side effects. Without protection, the cleanup fires,
  // cancels the active SSE stream, the backend sees a disconnect and marks the
  // trip FAILED, and the second mount fires a second POST /generate which gets
  // 409 Conflict.
  //
  // Fix: The cleanup queues the actual cancel into a microtask (Promise.resolve).
  // If the component remounts before the microtask runs (Strict Mode pattern),
  // the 'remounted' flag is set to true, and the deferred cancel is skipped.
  // On a true navigation-away unmount, no remount occurs, so the cancel fires.
  //
  // The service-level idempotency (subscribeToStream attaches to an existing
  // stream instead of aborting it) provides an additional safety layer.
  // ---------------------------------------------------------------------------

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  useEffect(() => {
    // On mount: clear any pending deferred-cancel from a previous Strict Mode
    // cleanup cycle by setting the live subscriptionRef (done by start()).
    // Nothing else needed here.

    return () => {
      // Queue the cancel asynchronously. If this is a Strict Mode synthetic
      // unmount, the component will remount synchronously before this
      // microtask runs. We detect that by checking whether subscriptionRef
      // still holds the same object after the microtask tick.
      const subscriptionAtCleanup = subscriptionRef.current;

      Promise.resolve().then(() => {
        // If the subscriptionRef now holds a DIFFERENT object, the component
        // re-mounted and called start() again — don't cancel.
        // If it holds the SAME object, this is a true unmount — cancel.
        if (subscriptionRef.current === subscriptionAtCleanup && subscriptionAtCleanup) {
          subscriptionAtCleanup.cancel();
          subscriptionRef.current = null;
        }
      });
    };
  }, []);

  const start = useCallback(() => {
    // Open the SSE stream (idempotent: attaches to existing stream if live,
    // or starts a new POST /generate if no active stream exists).
    // Note: we do NOT cancel any existing subscription here. The service-level
    // idempotency handles the case where a stream is already alive (Strict Mode
    // remount). The deferred-cancel cleanup effect handles true unmount cleanup.
    //
    // If this is a user-initiated retry after failure/cancellation, the
    // previous subscription will already be null (cleared in onError/onDone),
    // and the service will see no active stream and start a fresh one.

    // Reset store and transition to connecting
    storeReset();
    applyEvent("START");

    // Open the SSE stream (or attach to existing)
    const previous = subscriptionRef.current;
    const subscription = generationStreamService.subscribeToStream(tripId);
    subscriptionRef.current = subscription;
    if (previous && previous !== subscription) previous.cancel();

    subscription
      .onChunk((chunk: ItineraryChunk) => {
        if (!mountedRef.current || subscriptionRef.current !== subscription) return;

        // Keepalive chunks exist only to reset the idle timeout timer.
        // They carry no data and must not be stored or rendered.
        if (chunk.type === "keepalive") return;

        // Transition to streaming on first chunk
        const currentMachineState = useGenerationStore.getState().machineState;
        if (currentMachineState === "connecting") {
          applyEvent("CONNECTED");
        }

        receiveChunk(chunk);
      })
      .onDone((done: DoneChunk) => {
        if (!mountedRef.current || subscriptionRef.current !== subscription) return;
        subscriptionRef.current = null;
        recordDone(done);
      })
      .onError((err: ErrorChunk | Error) => {
        if (!mountedRef.current || subscriptionRef.current !== subscription) return;
        subscriptionRef.current = null;

        if (err instanceof Error && err.name === "AbortError") {
          // AbortError — user cancelled or timeout
          applyEvent("CANCEL");
          return;
        }

        if (err instanceof Error) {
          recordFailure(err.message);
          return;
        }

        // ErrorChunk from backend
        recordFailure(err.message, err.code);
      });
  }, [tripId, applyEvent, receiveChunk, recordDone, recordFailure, storeReset]);

  // ---------------------------------------------------------------------------
  // cancel — abort the stream
  // ---------------------------------------------------------------------------

  const cancel = useCallback(() => {
    if (subscriptionRef.current) {
      subscriptionRef.current.cancel();
      subscriptionRef.current = null;
    }
    applyEvent("CANCEL");
  }, [applyEvent]);

  // ---------------------------------------------------------------------------
  // reset — return to idle
  // ---------------------------------------------------------------------------

  const reset = useCallback(() => {
    // Reset store state to idle.
    // NOTE: We intentionally do NOT cancel the subscription here.
    // - For a user-initiated cancel: use cancel() instead, which both
    //   cancels the subscription and transitions state to 'cancelled'.
    // - For an unmount cleanup: the deferred-cancel effect handles it.
    // - For a retry after failure: subscriptionRef.current is already null
    //   (cleared in onError), so there is nothing to cancel.
    storeReset();
  }, [storeReset]);

  // ---------------------------------------------------------------------------
  // Cleanup on unmount — handled above by the deferred-cancel pattern.
  // The Strict Mode-safe cleanup effect (defined in the section above) replaces
  // the old synchronous cancel. See the explanation comment there.
  // ---------------------------------------------------------------------------

  // ---------------------------------------------------------------------------
  // Map internal machine state to public-facing GenerationState
  // The Phase 9A interface used "starting" for what is internally "connecting"
  // ---------------------------------------------------------------------------

  const state: GenerationState = machineState === "connecting" ? "starting" : machineState;

  return {
    state,
    chunks: events,
    progress,
    itineraryId,
    errorMessage,
    currentStep,
    completed: machineState === "completed",
    isActive: machineState === "connecting" || machineState === "streaming",
    start,
    cancel,
    reset,
  };
}
