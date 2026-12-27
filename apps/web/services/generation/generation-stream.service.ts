/**
 * GenerationStreamService — Phase 9H-B.
 *
 * Concrete implementation of the GenerationService interface.
 *
 * Architecture:
 *   - Uses fetch() + ReadableStream (NOT EventSource) because the backend
 *     requires POST with a JSON body. EventSource only supports GET.
 *   - Uses AbortController for cancellation and timeout.
 *   - Uses SSEParser for robust chunk reconstruction and event parsing.
 *   - Uses tokenStorage to inject the Authorization: Bearer header.
 *   - Zero UI code. Zero React. Zero Zustand imports.
 *
 * Endpoint (proven from backend audit):
 *   POST /api/v1/generate
 *   Body: { "trip_id": "<UUID>" }
 *   Response: text/event-stream
 *
 * SSE event format (proven):
 *   event: message
 *   data: {"type": "...", ...}\n\n
 *
 * Cancellation:
 *   - Call cancel() at any point — fires AbortController.abort().
 *   - Backend detects disconnect via GeneratorExit and marks trip FAILED.
 *   - No additional cancel API call needed.
 *
 * Timeout:
 *   - Connection timeout: 30s (before first byte received)
 *   - Stream idle timeout: 60s (between chunks)
 *   - Both use AbortController signals.
 *
 * Error handling:
 *   - HTTP error (non-2xx): treated as connection failure
 *   - Network error: caught from fetch rejection
 *   - Malformed JSON: parser returns { ok: false } — logged, skipped
 *   - ErrorChunk from backend: terminal failure
 *   - AbortError: triggers cancelled state
 */

import type {
  ItineraryChunk,
  DoneChunk,
  ErrorChunk,
} from "@/lib/types";
import type { GenerationService, GenerationParams, StreamSubscription } from "../generation.service";
import { tokenStorage } from "@/lib/auth/token-storage";
import { SSEParser } from "./sse-parser";

// ---------------------------------------------------------------------------
// Configuration
// ---------------------------------------------------------------------------

const API_BASE_URL =
  typeof process !== "undefined"
    ? (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000")
    : "http://localhost:8000";

/** Maximum time to wait for the first byte of the stream (ms). */
const CONNECTION_TIMEOUT_MS = 30_000;

/** Maximum time allowed between SSE chunks before treating as stale (ms).
 *  Set to 120s: real AI generation calls (especially for 30-day trips) may
 *  take up to 90s. The backend emits keepalive chunks every 25s during long
 *  AI phases to reset this timer. 120s ensures we only abort genuinely dead
 *  connections, not slow-but-alive ones. */
const STREAM_IDLE_TIMEOUT_MS = 120_000;

// ---------------------------------------------------------------------------
// Internal event handler types
// ---------------------------------------------------------------------------

type ChunkHandler = (chunk: ItineraryChunk) => void;
type DoneHandler = (done: DoneChunk) => void;
type ErrorHandler = (err: ErrorChunk | Error) => void;

// ---------------------------------------------------------------------------
// StreamSubscriptionImpl — fluent handle returned to callers
// ---------------------------------------------------------------------------

class StreamSubscriptionImpl implements StreamSubscription {
  private _chunkHandlers: ChunkHandler[] = [];
  private _doneHandlers: DoneHandler[] = [];
  private _errorHandlers: ErrorHandler[] = [];
  private _cancelFn: () => void;

  constructor(cancelFn: () => void) {
    this._cancelFn = cancelFn;
  }

  onChunk(handler: ChunkHandler): this {
    this._chunkHandlers.push(handler);
    return this;
  }

  onDone(handler: DoneHandler): this {
    this._doneHandlers.push(handler);
    return this;
  }

  onError(handler: ErrorHandler): this {
    this._errorHandlers.push(handler);
    return this;
  }

  cancel(): void {
    this._cancelFn();
  }

  // Internal: emit events to registered handlers
  _emitChunk(chunk: ItineraryChunk): void {
    this._chunkHandlers.forEach((h) => h(chunk));
  }

  _emitDone(done: DoneChunk): void {
    this._doneHandlers.forEach((h) => h(done));
  }

  _emitError(err: ErrorChunk | Error): void {
    if (process.env.NODE_ENV !== "production") {
      console.log("stream error", {
        status: (err as any).status,
        readyState: (err as any).readyState,
        event: err,
        reason: err instanceof Error ? err.message : (err as any).message,
      });
    }
    this._errorHandlers.forEach((h) => h(err));
  }
}

// ---------------------------------------------------------------------------
// GenerationStreamService
// ---------------------------------------------------------------------------

/**
 * Production SSE streaming service for itinerary generation.
 *
 * Lifecycle:
 *   1. startGeneration({ tripId }) — POSTs to /api/v1/generate with trip_id.
 *      The backend validates ownership, locks the trip, and begins streaming.
 *   2. subscribeToStream(tripId) — opens a new fetch() SSE connection, or
 *      attaches to an already-running stream (idempotent — React Strict Mode safe).
 *      Returns a StreamSubscription for reactive event handling.
 *   3. cancelGeneration(tripId) — aborts the fetch() stream.
 *
 * React Strict Mode safety:
 *   subscribeToStream() is idempotent per tripId. If a stream is already live
 *   for this tripId, the second call attaches a new subscriber to the existing
 *   stream's fan-out list without aborting the active stream or firing a second
 *   POST /generate. This prevents the React Strict Mode mount→cleanup→mount
 *   cycle from killing the active backend stream.
 *
 * Note: In Phase 9H-B, startGeneration() and subscribeToStream() are combined
 * in one fetch call because the backend opens the SSE stream immediately as the
 * response to the POST. There is no separate "start" then "subscribe" step.
 */
export class GenerationStreamService implements GenerationService {
  /**
   * Active abort controllers keyed by tripId.
   * Allows cancel() to abort a specific trip's stream.
   */
  private _controllers: Map<string, AbortController> = new Map();

  /**
   * Active subscription sets keyed by tripId.
   *
   * Each entry holds all subscriber objects currently listening to the stream
   * for that trip. New subscribeToStream() calls for an already-running tripId
   * add to this set instead of aborting the stream and starting a new POST.
   *
   * The Set is deleted when the stream terminates (done, error, or cancel).
   */
  private _subscriptions: Map<string, Set<StreamSubscriptionImpl>> = new Map();

  /**
   * Initiate generation for a trip.
   *
   * Because the backend opens the SSE stream as the POST response, this method
   * is a no-op in the combined fetch flow — subscribeToStream handles both.
   * Kept for interface compliance and potential future separation.
   */
  async startGeneration(_params: GenerationParams): Promise<void> {
    // The POST + stream open is handled atomically in subscribeToStream().
    // Nothing to do here in Phase 9H-B.
  }

  /**
   * Open or attach to the SSE stream for a trip.
   *
   * IDEMPOTENT: If a stream is already active for this tripId, a new
   * StreamSubscription is created and added to the existing stream's fan-out
   * list. No second POST /generate is fired. No abort is triggered.
   *
   * This makes subscribeToStream() safe to call twice for the same tripId —
   * which happens under React Strict Mode's mount → cleanup → remount cycle.
   *
   * @param tripId - The UUID of the trip to stream generation for.
   * @returns A StreamSubscription for reactive event handling.
   */
  subscribeToStream(tripId: string): StreamSubscription {
    // --- Idempotency check: is there already a live stream for this trip? ---
    const existingSet = this._subscriptions.get(tripId);
    if (existingSet && this._controllers.get(tripId) && !this._controllers.get(tripId)!.signal.aborted) {
      // Stream is alive. Attach a new subscriber to the fan-out list.
      if (process.env.NODE_ENV !== "production") {
        console.log("[GenerationStreamService] Attaching to existing stream for trip", tripId);
      }
      const subscriber = new StreamSubscriptionImpl(() => {
        // Removing this subscriber from the fan-out set.
        // Only abort the underlying stream when the last subscriber leaves.
        if (!existingSet.delete(subscriber)) return;
        if (!existingSet.size && this._subscriptions.get(tripId) === existingSet) {
          void this.cancelGeneration(tripId);
        }
        subscriber._emitError(Object.assign(new Error("Stream cancelled"), { name: "AbortError" }));
      });
      existingSet.add(subscriber);
      return subscriber;
    }

    // --- No active stream: start a new one ---

    // Abort any lingering (aborted) controller and subscription set.
    this._abortTrip(tripId);

    const controller = new AbortController();
    this._controllers.set(tripId, controller);

    const subscriptionSet = new Set<StreamSubscriptionImpl>();
    this._subscriptions.set(tripId, subscriptionSet);

    const subscription = new StreamSubscriptionImpl(() => {
      if (!subscriptionSet.delete(subscription)) return;
      if (!subscriptionSet.size && this._subscriptions.get(tripId) === subscriptionSet) {
        void this.cancelGeneration(tripId);
      }
      subscription._emitError(Object.assign(new Error("Stream cancelled"), { name: "AbortError" }));
    });
    subscriptionSet.add(subscription);

    // Start the streaming fetch asynchronously
    void this._streamFetch(tripId, controller, subscriptionSet);

    return subscription;
  }

  /**
   * Cancel an in-progress generation stream.
   * Fires AbortController.abort() — the backend detects disconnect and marks
   * the trip as FAILED (proven from orchestrator.py GeneratorExit handler).
   * Also clears the subscription set so no stale fan-out occurs.
   */
  async cancelGeneration(tripId: string): Promise<void> {
    this._subscriptions.delete(tripId);
    this._abortTrip(tripId);
  }

  // ---------------------------------------------------------------------------
  // Private — core streaming implementation
  // ---------------------------------------------------------------------------

  /**
   * Execute the streaming fetch and dispatch events to the subscription.
   *
   * All errors are caught and emitted via emitError() —
   * this method never throws.
   */
  private async _streamFetch(
    tripId: string,
    controller: AbortController,
    subscriptionSet: Set<StreamSubscriptionImpl>,
  ): Promise<void> {
    // Helper: emit an event to all current subscribers
    const emitChunk = (chunk: ItineraryChunk) =>
      subscriptionSet.forEach((s) => s._emitChunk(chunk));
    const emitDone = (done: DoneChunk) =>
      subscriptionSet.forEach((s) => s._emitDone(done));
    const emitError = (err: ErrorChunk | Error) =>
      subscriptionSet.forEach((s) => s._emitError(err));
    const parser = new SSEParser();

    // Connection timeout — abort if no response within 30s
    const connectionTimeoutId = setTimeout(() => {
      if (!controller.signal.aborted) {
        controller.abort(new Error("Connection timeout"));
      }
    }, CONNECTION_TIMEOUT_MS);

    try {
      const token = tokenStorage.getAccessToken();

      if (process.env.NODE_ENV !== "production") {
        console.log("[10] Opening SSE stream", {
          url: `${API_BASE_URL}/api/v1/generate`,
          authenticated: Boolean(token),
          trip_id: tripId,
        });
      }

      const response = await fetch(`${API_BASE_URL}/api/v1/generate`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Accept": "text/event-stream",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({ trip_id: tripId }),
        signal: controller.signal,
        // Disable request body caching
        cache: "no-store",
      });

      // Connection established — clear connection timeout
      clearTimeout(connectionTimeoutId);

      // Handle non-2xx HTTP responses (e.g., 409 Conflict, 404, 403)
      if (!response.ok) {
        let errorMessage = `HTTP ${response.status}`;
        try {
          const body = await response.json() as { detail?: string };
          if (body.detail) errorMessage = `${errorMessage}: ${body.detail}`;
        } catch {
          // Response body not JSON — use status text
          errorMessage = `${errorMessage}: ${response.statusText}`;
        }
        emitError(
          new Error(errorMessage),
        );
        return;
      }

      // Validate content type
      const contentType = response.headers.get("content-type") ?? "";
      if (!contentType.includes("text/event-stream")) {
        emitError(
          new Error(`Unexpected content-type: ${contentType}`),
        );
        return;
      }

      // Read the response body as a stream
      const body = response.body;
      if (!body) {
        emitError(new Error("Response body is null"));
        return;
      }

      if (process.env.NODE_ENV !== "production") {
        console.log("[11] Stream opened");
      }

      const reader = body.getReader();
      const decoder = new TextDecoder("utf-8");
      let streamCompleted = false;

      // Wire abort signal to reader cancellation.
      // In jsdom and some browser environments, reader.read() does not
      // automatically throw when AbortController.abort() is called.
      // By cancelling the reader explicitly, we cause the pending read()
      // to resolve with { done: true } (or throw), which exits the loop.
      const abortListener = () => {
        try {
          reader.cancel().catch(() => { /* ignore */ });
        } catch {
          // Already cancelled or locked
        }
      };
      controller.signal.addEventListener("abort", abortListener, { once: true });

      try {
        while (true) {
          // Check if already aborted before awaiting (fast path)
          if (controller.signal.aborted) {
            break;
          }

          // Idle timeout between chunks
          const idleTimeoutId = setTimeout(() => {
            if (!controller.signal.aborted) {
              controller.abort(new Error("Stream idle timeout"));
            }
          }, STREAM_IDLE_TIMEOUT_MS);

          let readResult: ReadableStreamReadResult<Uint8Array>;
          try {
            readResult = await reader.read();
          } finally {
            clearTimeout(idleTimeoutId);
          }

          // Check again after read completes
          if (controller.signal.aborted) {
            break;
          }

          const { done, value } = readResult;

          if (done) {
            // Stream closed by server — flush any remaining buffer
            const remaining = parser.flush();
            for (const result of remaining) {
              if (result.ok) {
                this._handleChunk(result.chunk, subscriptionSet, emitChunk, emitDone, emitError);
              }
              // else: log parse errors silently — don't crash
            }
            break;
          }

          // Decode the binary chunk to text
          const rawText = decoder.decode(value, { stream: true });

          // Feed through parser — may produce 0 or more events
          const results = parser.push(rawText);
          for (const result of results) {
            if (result.ok) {
              const terminated = this._handleChunk(result.chunk, subscriptionSet, emitChunk, emitDone, emitError);
              if (terminated) {
                streamCompleted = true;
                break;
              }
            }
            // else: malformed chunk — log silently, continue stream
          }

          if (streamCompleted) break;
        }
      } finally {
        // Clean up abort listener
        controller.signal.removeEventListener("abort", abortListener);
        // Always release the reader lock
        try {
          reader.releaseLock();
        } catch {
          // Already released or no lock
        }
      }

      if (process.env.NODE_ENV !== "production") {
        console.log("stream closed");
      }

      // If we exited the loop due to abort, emit the AbortError
      if (controller.signal.aborted && !streamCompleted) {
        const abortError = Object.assign(new Error("The operation was aborted"), {
          name: "AbortError",
        });
        emitError(abortError);
        return;
      }

    } catch (err) {
      clearTimeout(connectionTimeoutId);
      parser.reset();

      if (err instanceof Error && err.name === "AbortError") {
        // Aborted by cancel() or timeout — emit as Error for state transition
        // The hook/store decides whether this is "cancelled" or "failed"
        emitError(err);
        return;
      }

      // Network error, DNS failure, etc.
      const networkError =
        err instanceof Error
          ? err
          : new Error("Network error during generation stream");
      emitError(networkError);
    } finally {
      // Clean up controller and subscription set references
      if (this._controllers.get(tripId) === controller) {
        this._controllers.delete(tripId);
        this._subscriptions.delete(tripId);
      }
      subscriptionSet.clear();
    }
  }

  /**
   * Handle a single parsed ItineraryChunk.
   *
   * @returns true if the stream should terminate (DoneChunk or ErrorChunk received)
   */
  private _handleChunk(
    chunk: ItineraryChunk,
    _subscriptionSet: Set<StreamSubscriptionImpl>,
    emitChunk: (chunk: ItineraryChunk) => void,
    emitDone: (done: DoneChunk) => void,
    emitError: (err: ErrorChunk | Error) => void,
  ): boolean {
    // Emit the raw chunk for all handlers
    emitChunk(chunk);

    if (chunk.type === "done") {
      emitDone(chunk as DoneChunk);
      return true; // Terminal — stream ends
    }

    if (chunk.type === "error") {
      emitError(chunk as ErrorChunk);
      return true; // Terminal — stream ends
    }

    return false;
  }

  /**
   * Abort and clean up a trip's controller.
   */
  private _abortTrip(tripId: string): void {
    const existing = this._controllers.get(tripId);
    if (existing && !existing.signal.aborted) {
      existing.abort();
    }
    this._controllers.delete(tripId);
  }
}

// ---------------------------------------------------------------------------
// Singleton instance
// ---------------------------------------------------------------------------

/**
 * Singleton GenerationStreamService instance.
 *
 * Usage:
 *   import { generationStreamService } from "@/services/generation/generation-stream.service";
 *   const sub = generationStreamService.subscribeToStream(tripId);
 */
export const generationStreamService = new GenerationStreamService();
