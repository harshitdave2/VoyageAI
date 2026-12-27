/**
 * GenerationService — interface definition.
 *
 * Defines the contract for itinerary generation via SSE streaming.
 *
 * Phase 9H will implement this using the browser's native EventSource API.
 * The interface is designed now so:
 *   1. The hook layer (useGeneration) can be stubbed correctly
 *   2. Architecture decisions (reconnect, cancellation) are locked in
 *   3. Feature code can be written against the interface without needing
 *      the real implementation
 *
 * --- SSE Architecture ---
 *
 * The backend streams itinerary generation events as:
 *   event: message
 *   data: {"type": "status", "message": "Analysing trip...", ...}\n\n
 *
 * Chunk types (see @travel-planner/shared-types):
 *   StatusChunk     — progress updates (step N of M)
 *   TransportChunk  — transport decision finalised
 *   BudgetChunk     — budget allocation computed
 *   DayChunk        — one day of the itinerary completed
 *   ExplanationChunk— AI narrative text (may arrive in multiple chunks)
 *   DoneChunk       — generation complete, itinerary saved
 *   ErrorChunk      — generation failed
 *
 * Phase 9H implementation notes:
 *   - Use EventSource (native browser API) for GET-based SSE
 *   - The endpoint requires auth — attach token via cookie (withCredentials)
 *   - Implement exponential backoff reconnect (max 3 attempts)
 *   - Call cancel() on component unmount to close the EventSource
 */

import type {
  ItineraryChunk,
  DoneChunk,
  ErrorChunk,
} from "@/lib/types";

// ---------------------------------------------------------------------------
// Stream subscription handle
// ---------------------------------------------------------------------------

/**
 * Returned by `subscribeToStream()`. Allows the caller to:
 *   - React to individual chunks
 *   - Handle stream completion
 *   - Cancel the subscription on unmount
 */
export interface StreamSubscription {
  /** Called for each SSE chunk received during generation. */
  onChunk: (handler: (chunk: ItineraryChunk) => void) => StreamSubscription;
  /** Called when the stream ends successfully (DoneChunk received). */
  onDone: (handler: (chunk: DoneChunk) => void) => StreamSubscription;
  /** Called when the stream ends with an error (ErrorChunk or connection failure). */
  onError: (handler: (err: ErrorChunk | Error) => void) => StreamSubscription;
  /** Close the EventSource and stop receiving events. */
  cancel: () => void;
}

// ---------------------------------------------------------------------------
// Generation parameters
// ---------------------------------------------------------------------------

export interface GenerationParams {
  tripId: string;
  /** Force re-generation even if an itinerary already exists. */
  forceRegenerate?: boolean;
}

// ---------------------------------------------------------------------------
// GenerationService interface
// ---------------------------------------------------------------------------

export interface GenerationService {
  /**
   * Trigger itinerary generation for a trip.
   *
   * Phase 9H: POST /api/v1/trips/{trip_id}/generate
   * The backend sets the trip status to GENERATING and opens the SSE stream.
   */
  startGeneration(params: GenerationParams): Promise<void>;

  /**
   * Subscribe to the SSE stream for an in-progress generation.
   *
   * Phase 9H: Opens EventSource on /api/v1/trips/{trip_id}/generate
   * Returns a StreamSubscription for reactive event handling.
   *
   * Reconnect strategy:
   *   - Retry up to 3 times with exponential backoff (1s, 2s, 4s)
   *   - Give up and call onError if all retries fail
   */
  subscribeToStream(tripId: string): StreamSubscription;

  /**
   * Cancel an in-progress generation.
   * Phase 9H: Closes the EventSource (the backend detects disconnect and marks trip FAILED).
   */
  cancelGeneration(tripId: string): Promise<void>;
}
