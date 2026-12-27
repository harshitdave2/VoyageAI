/**
 * Auth store — Zustand global state for authentication.
 *
 * Holds only client-side auth state derived from the server session.
 * This store is the single source of truth for:
 *   - Whether a user is logged in
 *   - The current user's profile data
 *   - Auth loading state (used during session hydration on mount)
 *
 * Phase 9B: AuthProvider reads the /auth/me endpoint on mount and
 * populates this store. The store is never written to directly by
 * components — only by AuthProvider and AuthService callbacks.
 *
 * Usage:
 *   import { useAuthStore } from "@/store";
 *   const { user, isAuthenticated } = useAuthStore();
 */

import { create } from "zustand";
import type { UserProfile } from "@/services/auth.service";

// ---------------------------------------------------------------------------
// State shape
// ---------------------------------------------------------------------------

interface AuthState {
  /** Authenticated user profile. null = not logged in or not yet loaded. */
  user: UserProfile | null;
  /** True when a valid session exists. Derived from `user !== null`. */
  isAuthenticated: boolean;
  /** True while the session is being validated on initial load. */
  isLoading: boolean;
}

interface AuthActions {
  /** Set the authenticated user (called after login or session validation). */
  setUser: (user: UserProfile) => void;
  /** Clear the session (called after logout or 401 response). */
  clearUser: () => void;
  /** Set the loading state (called during session hydration). */
  setLoading: (loading: boolean) => void;
}

// ---------------------------------------------------------------------------
// Store
// ---------------------------------------------------------------------------

export const useAuthStore = create<AuthState & AuthActions>()((set) => ({
  // Initial state — unauthenticated, loading until first check completes
  user: null,
  isAuthenticated: false,
  isLoading: true,

  setUser: (user) =>
    set({ user, isAuthenticated: true, isLoading: false }),

  clearUser: () =>
    set({ user: null, isAuthenticated: false, isLoading: false }),

  setLoading: (isLoading) =>
    set({ isLoading }),
}));
