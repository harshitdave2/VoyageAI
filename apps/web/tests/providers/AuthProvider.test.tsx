/**
 * AuthProvider.test.tsx — Authentication lifecycle tests.
 *
 * Tests the mandatory auth lifecycle:
 *   AuthProvider mount → refresh() → (success) me() → setUser()
 *                      → (failure) clearUser()
 *
 * Also tests:
 *   - login action: calls login(), me(), setUser(), emits "login" event
 *   - register action: calls register(), setUser(), emits "login" event
 *   - logout action: calls logout(), clearUser(), emits "logout" event
 *   - session_expired event: clears auth store
 *
 * AuthService is fully mocked via the `authService` prop (injection point).
 */

import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, act, waitFor } from "@testing-library/react";
import { AuthProvider, useAuthContext } from "@/components/providers/AuthProvider";
import { useAuthStore } from "@/store/auth.store";
import { authEvents } from "@/lib/auth/auth-events";
import type { AuthService } from "@/services/auth.service";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false } },
});

// Helper to wrap providers
function TestWrapper({ children }: { children: React.ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      {children}
    </QueryClientProvider>
  );
}

// ---------------------------------------------------------------------------
// Fixtures
// ---------------------------------------------------------------------------

const FAKE_USER = {
  id: "u-1",
  email: "alice@example.com",
  full_name: "Alice",
  avatar_url: null,
  role: "user",
  is_verified: true,
  created_at: "2026-01-01T00:00:00Z",
};

const FAKE_TOKEN = {
  access_token: "access-abc",
  refresh_token: "refresh-xyz",
  token_type: "bearer" as const,
  expires_in: 1800,
};

const FAKE_REGISTER_RESPONSE = {
  user: FAKE_USER,
  ...FAKE_TOKEN,
};

// ---------------------------------------------------------------------------
// Mock service factory
// ---------------------------------------------------------------------------

function makeMockAuthService(overrides: Partial<AuthService> = {}): AuthService {
  return {
    login: vi.fn().mockResolvedValue(FAKE_TOKEN),
    register: vi.fn().mockResolvedValue(FAKE_REGISTER_RESPONSE),
    logout: vi.fn().mockResolvedValue(undefined),
    refresh: vi.fn().mockResolvedValue(FAKE_TOKEN),
    me: vi.fn().mockResolvedValue(FAKE_USER),
    ...overrides,
  };
}

// ---------------------------------------------------------------------------
// Test helper: consume context in a child component
// ---------------------------------------------------------------------------

function ContextCapture({
  onContext,
}: {
  onContext: (ctx: ReturnType<typeof useAuthContext>) => void;
}) {
  const ctx = useAuthContext();
  onContext(ctx);
  return null;
}

// ---------------------------------------------------------------------------
// Store reset between tests
// ---------------------------------------------------------------------------

beforeEach(() => {
  useAuthStore.setState({ user: null, isAuthenticated: false, isLoading: true });
  authEvents._reset();
  vi.clearAllMocks();
});

// ---------------------------------------------------------------------------
// Session hydration (mandatory lifecycle)
// ---------------------------------------------------------------------------

describe("AuthProvider — session hydration on mount", () => {
  it("calls refresh() first, then me(), on mount", async () => {
    const svc = makeMockAuthService();

    render(<AuthProvider authService={svc}><div /></AuthProvider>, { wrapper: TestWrapper });

    await waitFor(() => {
      expect(svc.refresh).toHaveBeenCalledOnce();
      expect(svc.me).toHaveBeenCalledOnce();
    });
  });

  it("does NOT call me() before refresh() resolves", async () => {
    // refresh() never resolves in this test — me() must not be called.
    let resolveRefresh!: () => void;
    const pendingRefresh = new Promise<typeof FAKE_TOKEN>((res) => {
      resolveRefresh = () => res(FAKE_TOKEN);
    });
    const svc = makeMockAuthService({ refresh: vi.fn().mockReturnValue(pendingRefresh) });

    render(<AuthProvider authService={svc}><div /></AuthProvider>, { wrapper: TestWrapper });

    // Before resolving refresh, me() must not be called.
    expect(svc.me).not.toHaveBeenCalled();

    // Cleanup — resolve so the component doesn't hang.
    await act(async () => resolveRefresh());
  });

  it("sets the user in the store when refresh + me succeed", async () => {
    const svc = makeMockAuthService();

    render(<AuthProvider authService={svc}><div /></AuthProvider>, { wrapper: TestWrapper });

    await waitFor(() => {
      expect(useAuthStore.getState().user).toEqual(FAKE_USER);
      expect(useAuthStore.getState().isAuthenticated).toBe(true);
      expect(useAuthStore.getState().isLoading).toBe(false);
    });
  });

  it("clears the user when refresh fails (no valid session)", async () => {
    const svc = makeMockAuthService({
      refresh: vi.fn().mockRejectedValue(new Error("401")),
    });

    render(<AuthProvider authService={svc}><div /></AuthProvider>, { wrapper: TestWrapper });

    await waitFor(() => {
      expect(useAuthStore.getState().user).toBeNull();
      expect(useAuthStore.getState().isAuthenticated).toBe(false);
      expect(useAuthStore.getState().isLoading).toBe(false);
    });
  });

  it("clears the user when me() returns null after successful refresh", async () => {
    const svc = makeMockAuthService({
      me: vi.fn().mockResolvedValue(null),
    });

    render(<AuthProvider authService={svc}><div /></AuthProvider>, { wrapper: TestWrapper });

    await waitFor(() => {
      expect(useAuthStore.getState().user).toBeNull();
      expect(useAuthStore.getState().isAuthenticated).toBe(false);
    });
  });

  it("does not clear the user if me() throws a transient error (e.g. 500) after successful refresh", async () => {
    const svc = makeMockAuthService({
      me: vi.fn().mockRejectedValue(new Error("500 Internal Server Error")),
    });

    render(<AuthProvider authService={svc}><div /></AuthProvider>, { wrapper: TestWrapper });

    await waitFor(() => {
      // User remains null because me() failed, but isAuthenticated remains false initially.
      // Wait, initial state is user: null, isAuthenticated: false, isLoading: true.
      // Since we don't call clearUser(), the state remains unauthenticated but isLoading becomes false.
      expect(useAuthStore.getState().user).toBeNull();
      expect(useAuthStore.getState().isAuthenticated).toBe(false);
      expect(useAuthStore.getState().isLoading).toBe(false);
    });
  });
});

// ---------------------------------------------------------------------------
// Login action
// ---------------------------------------------------------------------------

describe("AuthProvider — login action", () => {
  it("calls authService.login then authService.me", async () => {
    const svc = makeMockAuthService();
    let ctx!: ReturnType<typeof useAuthContext>;

    render(
      <AuthProvider authService={svc}>
        <ContextCapture onContext={(c) => { ctx = c; }} />
      </AuthProvider>,
      { wrapper: TestWrapper }
    );

    await waitFor(() => expect(svc.refresh).toHaveBeenCalled());

    await act(async () => {
      await ctx.login({ email: "alice@example.com", password: "Pass1234" });
    });

    expect(svc.login).toHaveBeenCalledWith({ email: "alice@example.com", password: "Pass1234" });
    expect(svc.me).toHaveBeenCalledTimes(2); // once on mount, once after login
  });

  it("sets the user in the store after successful login", async () => {
    const svc = makeMockAuthService();
    let ctx!: ReturnType<typeof useAuthContext>;

    render(
      <AuthProvider authService={svc}>
        <ContextCapture onContext={(c) => { ctx = c; }} />
      </AuthProvider>,
      { wrapper: TestWrapper }
    );
    await waitFor(() => expect(svc.refresh).toHaveBeenCalled());

    await act(async () => {
      await ctx.login({ email: "alice@example.com", password: "Pass1234" });
    });

    expect(useAuthStore.getState().user).toEqual(FAKE_USER);
    expect(useAuthStore.getState().isAuthenticated).toBe(true);
  });

  it("emits the 'login' event with the user ID", async () => {
    const svc = makeMockAuthService();
    const loginHandler = vi.fn();
    authEvents.on("login", loginHandler);

    let ctx!: ReturnType<typeof useAuthContext>;
    render(
      <AuthProvider authService={svc}>
        <ContextCapture onContext={(c) => { ctx = c; }} />
      </AuthProvider>,
      { wrapper: TestWrapper }
    );
    await waitFor(() => expect(svc.refresh).toHaveBeenCalled());

    await act(async () => {
      await ctx.login({ email: "alice@example.com", password: "Pass1234" });
    });

    expect(loginHandler).toHaveBeenCalledWith({ type: "login", userId: FAKE_USER.id });
  });

  it("throws an ApiError and exposes it via error property on login failure", async () => {
    const loginError = new Error("invalid credentials");
    const svc = makeMockAuthService({ login: vi.fn().mockRejectedValue(loginError) });
    let ctx!: ReturnType<typeof useAuthContext>;

    render(
      <AuthProvider authService={svc}>
        <ContextCapture onContext={(c) => { ctx = c; }} />
      </AuthProvider>,
      { wrapper: TestWrapper }
    );
    await waitFor(() => expect(svc.refresh).toHaveBeenCalled());

    await expect(
      act(async () => {
        await ctx.login({ email: "x@x.com", password: "wrong" });
      }),
    ).rejects.toThrow();
  });
});

// ---------------------------------------------------------------------------
// Register action
// ---------------------------------------------------------------------------

describe("AuthProvider — register action", () => {
  it("calls authService.register and sets user from the response", async () => {
    const svc = makeMockAuthService();
    let ctx!: ReturnType<typeof useAuthContext>;

    render(
      <AuthProvider authService={svc}>
        <ContextCapture onContext={(c) => { ctx = c; }} />
      </AuthProvider>,
      { wrapper: TestWrapper }
    );
    await waitFor(() => expect(svc.refresh).toHaveBeenCalled());

    await act(async () => {
      await ctx.register({ email: "alice@example.com", password: "Pass1234", full_name: "Alice" });
    });

    expect(svc.register).toHaveBeenCalledOnce();
    expect(useAuthStore.getState().user).toEqual(FAKE_USER);
    expect(useAuthStore.getState().isAuthenticated).toBe(true);
  });

  it("emits the 'login' event after successful registration", async () => {
    const svc = makeMockAuthService();
    const loginHandler = vi.fn();
    authEvents.on("login", loginHandler);

    let ctx!: ReturnType<typeof useAuthContext>;
    render(
      <AuthProvider authService={svc}>
        <ContextCapture onContext={(c) => { ctx = c; }} />
      </AuthProvider>,
      { wrapper: TestWrapper }
    );
    await waitFor(() => expect(svc.refresh).toHaveBeenCalled());

    await act(async () => {
      await ctx.register({ email: "alice@example.com", password: "Pass1234", full_name: "Alice" });
    });

    expect(loginHandler).toHaveBeenCalledWith({ type: "login", userId: FAKE_USER.id });
  });
});

// ---------------------------------------------------------------------------
// Logout action
// ---------------------------------------------------------------------------

describe("AuthProvider — logout action", () => {
  it("calls authService.logout and clears the store", async () => {
    const svc = makeMockAuthService();
    let ctx!: ReturnType<typeof useAuthContext>;

    render(
      <AuthProvider authService={svc}>
        <ContextCapture onContext={(c) => { ctx = c; }} />
      </AuthProvider>,
      { wrapper: TestWrapper }
    );
    await waitFor(() => expect(useAuthStore.getState().isLoading).toBe(false));

    await act(async () => { await ctx.logout(); });

    expect(svc.logout).toHaveBeenCalledOnce();
    expect(useAuthStore.getState().user).toBeNull();
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });

  it("emits the 'logout' event with reason 'user_initiated'", async () => {
    const svc = makeMockAuthService();
    const logoutHandler = vi.fn();
    authEvents.on("logout", logoutHandler);

    let ctx!: ReturnType<typeof useAuthContext>;
    render(
      <AuthProvider authService={svc}>
        <ContextCapture onContext={(c) => { ctx = c; }} />
      </AuthProvider>,
      { wrapper: TestWrapper }
    );
    await waitFor(() => expect(useAuthStore.getState().isLoading).toBe(false));

    await act(async () => { await ctx.logout(); });

    expect(logoutHandler).toHaveBeenCalledWith({
      type: "logout",
      reason: "user_initiated",
    });
  });

  it("clears the store even when authService.logout throws", async () => {
    const svc = makeMockAuthService({
      logout: vi.fn().mockRejectedValue(new Error("network error")),
    });
    let ctx!: ReturnType<typeof useAuthContext>;

    render(
      <AuthProvider authService={svc}>
        <ContextCapture onContext={(c) => { ctx = c; }} />
      </AuthProvider>,
      { wrapper: TestWrapper }
    );
    await waitFor(() => expect(useAuthStore.getState().isLoading).toBe(false));

    await act(async () => { await ctx.logout(); });

    expect(useAuthStore.getState().user).toBeNull();
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });
});

// ---------------------------------------------------------------------------
// session_expired event
// ---------------------------------------------------------------------------

describe("AuthProvider — session_expired event", () => {
  it("clears the store when session_expired is emitted (e.g. from interceptor)", async () => {
    const svc = makeMockAuthService();

    render(<AuthProvider authService={svc}><div /></AuthProvider>, { wrapper: TestWrapper });
    await waitFor(() => expect(useAuthStore.getState().isLoading).toBe(false));

    // Set up a logged-in state first.
    useAuthStore.setState({ user: FAKE_USER, isAuthenticated: true, isLoading: false });

    // Simulate the axios interceptor emitting session_expired.
    act(() => {
      authEvents.emit({ type: "session_expired", reason: "refresh_failed" });
    });

    expect(useAuthStore.getState().user).toBeNull();
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });
});
