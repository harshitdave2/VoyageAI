/**
 * auth-events.test.ts — AuthEventBus pub/sub lifecycle tests.
 *
 * Verifies:
 *   - on() registers handlers
 *   - off() removes handlers
 *   - emit() calls handlers in registration order
 *   - Handler errors are caught (don't propagate)
 *   - Handlers for a different event type are not called
 *   - _reset() clears all handlers (test isolation utility)
 */

import { describe, it, expect, vi, beforeEach } from "vitest";
import { authEvents } from "@/lib/auth/auth-events";
import type { AuthEvent, AuthEventHandler } from "@/lib/auth/auth-events";

describe("authEvents — on / emit", () => {
  beforeEach(() => {
    authEvents._reset();
  });

  it("calls a registered handler when the event fires", () => {
    const handler = vi.fn();
    authEvents.on("login", handler);

    const event: AuthEvent = { type: "login", userId: "u-1" };
    authEvents.emit(event);

    expect(handler).toHaveBeenCalledOnce();
    expect(handler).toHaveBeenCalledWith(event);
  });

  it("calls multiple handlers in registration order", () => {
    const order: number[] = [];
    authEvents.on("login", () => order.push(1));
    authEvents.on("login", () => order.push(2));
    authEvents.on("login", () => order.push(3));

    authEvents.emit({ type: "login", userId: "u-2" });
    expect(order).toEqual([1, 2, 3]);
  });

  it("does not call a handler for a different event type", () => {
    const loginHandler = vi.fn();
    const logoutHandler = vi.fn();

    authEvents.on("login", loginHandler);
    authEvents.on("logout", logoutHandler);

    authEvents.emit({ type: "login", userId: "u-3" });

    expect(loginHandler).toHaveBeenCalledOnce();
    expect(logoutHandler).not.toHaveBeenCalled();
  });

  it("passes the full event payload to the handler", () => {
    const handler = vi.fn();
    authEvents.on("logout", handler);

    authEvents.emit({ type: "logout", reason: "user_initiated" });

    expect(handler).toHaveBeenCalledWith({
      type: "logout",
      reason: "user_initiated",
    });
  });

  it("does nothing if no handlers are registered", () => {
    // Should not throw.
    expect(() =>
      authEvents.emit({ type: "session_expired", reason: "refresh_failed" }),
    ).not.toThrow();
  });
});

describe("authEvents — off", () => {
  beforeEach(() => {
    authEvents._reset();
  });

  it("stops calling a handler after off()", () => {
    const handler: AuthEventHandler = vi.fn();
    authEvents.on("login", handler);
    authEvents.off("login", handler);

    authEvents.emit({ type: "login", userId: "u-4" });

    expect(handler).not.toHaveBeenCalled();
  });

  it("is safe to call off() for a never-registered handler", () => {
    const handler: AuthEventHandler = vi.fn();
    expect(() => authEvents.off("login", handler)).not.toThrow();
  });

  it("removes only the specified handler, leaving others intact", () => {
    const a = vi.fn();
    const b = vi.fn();

    authEvents.on("login", a);
    authEvents.on("login", b);
    authEvents.off("login", a);

    authEvents.emit({ type: "login", userId: "u-5" });

    expect(a).not.toHaveBeenCalled();
    expect(b).toHaveBeenCalledOnce();
  });

  it("registering the same handler twice has no double-call effect", () => {
    const handler = vi.fn();
    authEvents.on("login", handler);
    authEvents.on("login", handler); // duplicate — Set deduplicates

    authEvents.emit({ type: "login", userId: "u-6" });

    expect(handler).toHaveBeenCalledOnce();
  });
});

describe("authEvents — error isolation", () => {
  beforeEach(() => {
    authEvents._reset();
  });

  it("catches a handler error and continues calling other handlers", () => {
    const badHandler = vi.fn().mockImplementation(() => {
      throw new Error("handler exploded");
    });
    const goodHandler = vi.fn();

    authEvents.on("login", badHandler);
    authEvents.on("login", goodHandler);

    // Should not throw despite badHandler.
    expect(() =>
      authEvents.emit({ type: "login", userId: "u-7" }),
    ).not.toThrow();

    expect(badHandler).toHaveBeenCalledOnce();
    expect(goodHandler).toHaveBeenCalledOnce();
  });
});

describe("authEvents — _reset", () => {
  it("clears all handlers so subsequent emits are no-ops", () => {
    const handler = vi.fn();
    authEvents.on("login", handler);
    authEvents._reset();

    authEvents.emit({ type: "login", userId: "u-8" });

    expect(handler).not.toHaveBeenCalled();
  });
});
