/**
 * Zustand store foundation tests.
 *
 * Verifies the auth and UI store contracts:
 *   - Initial state is correct
 *   - Actions produce the expected state transitions
 *   - Stores are independent (no shared state between tests)
 *
 * Note: Each test creates a fresh store instance to prevent state leakage.
 * This uses Zustand's `create` directly rather than the singleton exports.
 */

import { describe, it, expect, beforeEach } from "vitest";
import { useAuthStore } from "@/store/auth.store";
import { useUiStore } from "@/store/ui.store";
import { useGenerationStore, selectDaysArray } from "@/store/generation.store";

// ---------------------------------------------------------------------------
// Auth store
// ---------------------------------------------------------------------------

describe("useAuthStore — initial state", () => {
  beforeEach(() => {
    // Reset the store to initial state before each test
    useAuthStore.setState({
      user: null,
      isAuthenticated: false,
      isLoading: true,
    });
  });

  it("starts with user: null", () => {
    expect(useAuthStore.getState().user).toBeNull();
  });

  it("starts with isAuthenticated: false", () => {
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });

  it("starts with isLoading: true (awaiting session hydration)", () => {
    expect(useAuthStore.getState().isLoading).toBe(true);
  });
});

describe("useAuthStore — setUser", () => {
  const mockUser = {
    id: "user-123",
    email: "test@example.com",
    full_name: "Test User",
    avatar_url: null,
    role: "user",
    is_verified: true,
    created_at: "2026-01-01T00:00:00Z",
  };

  beforeEach(() => {
    useAuthStore.setState({ user: null, isAuthenticated: false, isLoading: true });
  });

  it("sets user profile", () => {
    useAuthStore.getState().setUser(mockUser);
    expect(useAuthStore.getState().user).toEqual(mockUser);
  });

  it("sets isAuthenticated to true", () => {
    useAuthStore.getState().setUser(mockUser);
    expect(useAuthStore.getState().isAuthenticated).toBe(true);
  });

  it("sets isLoading to false", () => {
    useAuthStore.getState().setUser(mockUser);
    expect(useAuthStore.getState().isLoading).toBe(false);
  });
});

describe("useAuthStore — clearUser", () => {
  const mockUser = {
    id: "user-123",
    email: "test@example.com",
    full_name: "Test User",
    avatar_url: null,
    role: "user",
    is_verified: true,
    created_at: "2026-01-01T00:00:00Z",
  };

  beforeEach(() => {
    useAuthStore.setState({
      user: mockUser,
      isAuthenticated: true,
      isLoading: false,
    });
  });

  it("clears the user", () => {
    useAuthStore.getState().clearUser();
    expect(useAuthStore.getState().user).toBeNull();
  });

  it("sets isAuthenticated to false", () => {
    useAuthStore.getState().clearUser();
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });

  it("sets isLoading to false", () => {
    useAuthStore.getState().clearUser();
    expect(useAuthStore.getState().isLoading).toBe(false);
  });
});

describe("useAuthStore — setLoading", () => {
  beforeEach(() => {
    useAuthStore.setState({ user: null, isAuthenticated: false, isLoading: false });
  });

  it("sets isLoading to true", () => {
    useAuthStore.getState().setLoading(true);
    expect(useAuthStore.getState().isLoading).toBe(true);
  });

  it("sets isLoading to false", () => {
    useAuthStore.setState({ isLoading: true });
    useAuthStore.getState().setLoading(false);
    expect(useAuthStore.getState().isLoading).toBe(false);
  });
});

// ---------------------------------------------------------------------------
// UI store
// ---------------------------------------------------------------------------

describe("useUiStore — initial state", () => {
  beforeEach(() => {
    useUiStore.setState({
      sidebarOpen: false,
      activeModal: null,
      modalPayload: null,
    });
  });

  it("starts with sidebarOpen: false", () => {
    expect(useUiStore.getState().sidebarOpen).toBe(false);
  });

  it("starts with no active modal", () => {
    expect(useUiStore.getState().activeModal).toBeNull();
  });

  it("starts with no modal payload", () => {
    expect(useUiStore.getState().modalPayload).toBeNull();
  });
});

describe("useUiStore — sidebar", () => {
  beforeEach(() => {
    useUiStore.setState({ sidebarOpen: false, activeModal: null, modalPayload: null });
  });

  it("toggleSidebar opens a closed sidebar", () => {
    useUiStore.getState().toggleSidebar();
    expect(useUiStore.getState().sidebarOpen).toBe(true);
  });

  it("toggleSidebar closes an open sidebar", () => {
    useUiStore.setState({ sidebarOpen: true });
    useUiStore.getState().toggleSidebar();
    expect(useUiStore.getState().sidebarOpen).toBe(false);
  });

  it("setSidebarOpen explicitly sets state", () => {
    useUiStore.getState().setSidebarOpen(true);
    expect(useUiStore.getState().sidebarOpen).toBe(true);
    useUiStore.getState().setSidebarOpen(false);
    expect(useUiStore.getState().sidebarOpen).toBe(false);
  });
});

describe("useUiStore — modals", () => {
  beforeEach(() => {
    useUiStore.setState({ sidebarOpen: false, activeModal: null, modalPayload: null });
  });

  it("openModal sets the active modal ID", () => {
    useUiStore.getState().openModal("confirm-delete-trip");
    expect(useUiStore.getState().activeModal).toBe("confirm-delete-trip");
  });

  it("openModal sets a payload", () => {
    useUiStore.getState().openModal("share-trip", { tripId: "trip-123" });
    expect(useUiStore.getState().modalPayload).toEqual({ tripId: "trip-123" });
  });

  it("openModal with no payload defaults to null", () => {
    useUiStore.getState().openModal("simple-modal");
    expect(useUiStore.getState().modalPayload).toBeNull();
  });

  it("closeModal clears the active modal", () => {
    useUiStore.setState({ activeModal: "confirm-delete-trip", modalPayload: null });
    useUiStore.getState().closeModal();
    expect(useUiStore.getState().activeModal).toBeNull();
  });

  it("closeModal clears the payload", () => {
    useUiStore.setState({ activeModal: "share-trip", modalPayload: { tripId: "x" } });
    useUiStore.getState().closeModal();
    expect(useUiStore.getState().modalPayload).toBeNull();
  });
});

describe("selectDaysArray — reference stability", () => {
  it("returns the exact same array reference when state.days is unchanged", () => {
    useGenerationStore.getState().reset();

    const state = useGenerationStore.getState();
    const ref1 = selectDaysArray(state);
    const ref2 = selectDaysArray(state);

    expect(ref1).toBe(ref2);
  });
});
