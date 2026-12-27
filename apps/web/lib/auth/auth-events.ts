/**
 * Auth event bus.
 *
 * A lightweight synchronous pub/sub channel for authentication lifecycle
 * events. This module has zero dependencies on React, Zustand, or any
 * other framework — it is plain TypeScript.
 *
 * Purpose:
 *   Decouple authentication state changes from consumers (SSE, WebSocket,
 *   analytics, streaming) without requiring those consumers to subscribe to
 *   React context or Zustand directly.
 *
 * Design:
 *   - Only AuthProvider emits events.
 *   - Any module may subscribe/unsubscribe.
 *   - Handlers run synchronously in subscription order.
 *   - No event queueing — if no subscribers are registered when an event
 *     fires, the event is dropped (fire-and-forget).
 *
 * Multi-tab synchronization (Phase 9M-F2 P3):
 *   - BroadcastChannel ("voyage_auth") propagates login / logout /
 *     session_expired events to all other tabs of the same origin.
 *   - Each receiving tab calls _dispatchLocally() — it fires that tab's
 *     own subscribers without re-broadcasting (prevents infinite loops).
 *   - Fallback: browsers without BroadcastChannel (Safari < 15.4) use the
 *     localStorage `storage` event, which also fires only in OTHER tabs.
 *   - Access tokens are NEVER included in broadcast messages. Tokens remain
 *     memory-only per the established security contract.
 *   - The constructor is SSR-safe: all browser APIs are guarded by
 *     `typeof window !== "undefined"`.
 *
 * Future consumers (Phase 9H+):
 *   authEvents.on("session_expired", () => eventSource.close());
 *   authEvents.on("logout", () => cancelPendingStreamRequests());
 *
 * Usage:
 *   import { authEvents } from "@/lib/auth";
 *
 *   // Subscribe:
 *   authEvents.on("login", (event) => console.log("logged in", event.userId));
 *
 *   // Unsubscribe:
 *   authEvents.off("login", handler);
 *
 *   // Emit (AuthProvider only):
 *   authEvents.emit({ type: "login", userId: user.id });
 */

// ---------------------------------------------------------------------------
// Event types
// ---------------------------------------------------------------------------

export type AuthEventType = "login" | "logout" | "session_expired";

export interface AuthEvent {
  /** The type of authentication lifecycle event. */
  type: AuthEventType;
  /**
   * The authenticated user's ID.
   * Present only on "login" events.
   */
  userId?: string;
  /**
   * Human-readable reason for the event.
   * Present on "logout" and "session_expired".
   *
   * Examples:
   *   "user_initiated" — explicit logout call
   *   "refresh_failed" — session_expired because refresh token invalid
   *   "account_inactive" — session_expired because account was deactivated
   */
  reason?: string;
}

export type AuthEventHandler = (event: AuthEvent) => void;

// ---------------------------------------------------------------------------
// Cross-tab broadcast channel name and localStorage fallback key
// ---------------------------------------------------------------------------

/** BroadcastChannel name shared across all tabs of this application. */
const BROADCAST_CHANNEL_NAME = "voyage_auth";

/**
 * localStorage key used as a BroadcastChannel fallback.
 * Writing to this key in one tab fires the `storage` event in all OTHER tabs.
 * Access tokens are never written here — only the serialized AuthEvent.
 */
const STORAGE_EVENT_KEY = "_voyage_auth_event";

// ---------------------------------------------------------------------------
// Event bus implementation
// ---------------------------------------------------------------------------

class AuthEventBus {
  private readonly _handlers = new Map<AuthEventType, Set<AuthEventHandler>>();

  /**
   * BroadcastChannel instance, or null when unsupported or on the server.
   * Initialized lazily in the constructor (browser-only).
   */
  private _channel: BroadcastChannel | null = null;

  /**
   * localStorage storage-event listener used as a BroadcastChannel fallback.
   * Stored so it can be removed on _reset().
   */
  private _storageListener: ((e: StorageEvent) => void) | null = null;

  constructor() {
    // All browser APIs are guarded: this module is imported in both SSR
    // (Next.js server rendering) and CSR (browser) contexts.
    if (typeof window === "undefined") return;

    // Use typeof check (not `in`) to avoid TypeScript narrowing `window` to
    // `never` in the else branch. `BroadcastChannel` is declared on Window, so
    // the `in` operator's negative narrowing produces an impossible type.
    if (typeof BroadcastChannel !== "undefined") {
      // Primary path: BroadcastChannel is supported (all modern browsers).
      this._channel = new BroadcastChannel(BROADCAST_CHANNEL_NAME);
      this._channel.onmessage = (e: MessageEvent<AuthEvent>) => {
        // Dispatch locally only — do NOT re-broadcast to prevent infinite loops.
        this._dispatchLocally(e.data);
      };
    } else {
      // Fallback path: use the `storage` event (fires only in OTHER tabs).
      // localStorage.setItem triggers storage events in sibling tabs but NOT
      // in the tab that called setItem, so no loop prevention is needed.
      this._storageListener = (e: StorageEvent): void => {
        if (e.key !== STORAGE_EVENT_KEY || !e.newValue) return;
        try {
          const event = JSON.parse(e.newValue) as AuthEvent;
          this._dispatchLocally(event);
        } catch {
          // Ignore malformed or unrelated storage events.
        }
      };
      window.addEventListener("storage", this._storageListener);
    }
  }

  // ---------------------------------------------------------------------------
  // Public API
  // ---------------------------------------------------------------------------

  /**
   * Subscribe to an authentication event.
   *
   * The same handler can be registered once per event type.
   * Registering the same handler twice has no effect.
   *
   * @param type    The event type to subscribe to.
   * @param handler The callback to invoke when the event fires.
   */
  on(type: AuthEventType, handler: AuthEventHandler): void {
    if (!this._handlers.has(type)) {
      this._handlers.set(type, new Set());
    }
    this._handlers.get(type)!.add(handler);
  }

  /**
   * Unsubscribe a handler from an event type.
   *
   * Safe to call even if the handler was never registered.
   *
   * @param type    The event type to unsubscribe from.
   * @param handler The handler to remove.
   */
  off(type: AuthEventType, handler: AuthEventHandler): void {
    this._handlers.get(type)?.delete(handler);
  }

  /**
   * Emit an authentication event to all registered handlers in this tab,
   * and broadcast it to all other tabs via BroadcastChannel / localStorage.
   *
   * Handlers are called synchronously in the order they were registered.
   * Errors thrown by handlers are caught and logged — one misbehaving
   * handler does not prevent others from running.
   *
   * This method is intended to be called ONLY by AuthProvider.
   * Do not call emit() from components, hooks, or services.
   *
   * @param event The event to dispatch.
   */
  emit(event: AuthEvent): void {
    // 1. Fire synchronously for all subscribers in THIS tab.
    this._dispatchLocally(event);
    // 2. Propagate to all OTHER tabs (P3: multi-tab synchronization).
    this._broadcastToOtherTabs(event);
  }

  /**
   * Remove all handlers for all event types and close the BroadcastChannel.
   * Intended for use in tests only.
   */
  _reset(): void {
    this._handlers.clear();

    if (this._channel) {
      this._channel.close();
      this._channel = null;
    }

    if (this._storageListener && typeof window !== "undefined") {
      window.removeEventListener("storage", this._storageListener);
      this._storageListener = null;
    }
  }

  // ---------------------------------------------------------------------------
  // Private helpers
  // ---------------------------------------------------------------------------

  /**
   * Dispatch an event to all in-tab subscribers without broadcasting.
   * Used both for locally-emitted events and for events received from other tabs.
   */
  private _dispatchLocally(event: AuthEvent): void {
    const handlers = this._handlers.get(event.type);
    if (!handlers || handlers.size === 0) return;

    for (const handler of handlers) {
      try {
        handler(event);
      } catch (err) {
        // Never let a subscriber crash the auth lifecycle.
        console.error(`[auth-events] Handler for "${event.type}" threw:`, err);
      }
    }
  }

  /**
   * Send the event to all other open tabs of this application.
   *
   * Uses BroadcastChannel when available (preferred). Falls back to writing
   * a JSON-serialized event to localStorage, which the `storage` event
   * listener in other tabs picks up.
   *
   * Access tokens are NEVER included — only the AuthEvent shape is sent.
   */
  private _broadcastToOtherTabs(event: AuthEvent): void {
    if (this._channel) {
      try {
        this._channel.postMessage(event);
      } catch {
        // Channel may have been closed (e.g. during test teardown). Ignore.
      }
      return;
    }

    // localStorage fallback: storage events fire in OTHER tabs, not this one.
    if (this._storageListener && typeof window !== "undefined") {
      try {
        localStorage.setItem(STORAGE_EVENT_KEY, JSON.stringify(event));
      } catch {
        // localStorage may be unavailable (private browsing, quota exceeded).
        // Auth still works within the tab — cross-tab sync simply degrades.
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Singleton export
// ---------------------------------------------------------------------------

/**
 * The application-wide auth event bus.
 *
 * Import this singleton from "@/lib/auth" and call .on() to subscribe.
 * AuthProvider is the only emitter.
 *
 * Cross-tab synchronization is built in (Phase 9M-F2 P3):
 *   - Logout in Tab A automatically triggers logout handling in Tab B.
 *   - session_expired in Tab A clears Tab B's auth state.
 *   - Access tokens are never shared across tabs.
 */
export const authEvents = new AuthEventBus();
