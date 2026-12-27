/**
 * useAuth — primary authentication hook.
 *
 * The single interface for all auth-related operations in components and pages.
 * Components NEVER import from the auth store or auth service directly.
 *
 * State (from Zustand store — written only by AuthProvider):
 *   user            — the authenticated user profile, or null
 *   isAuthenticated — true when a valid session exists
 *   isLoading       — true during session hydration (initial page load)
 *
 * Actions (from AuthProvider context — executed by AuthProvider):
 *   login(credentials)  — authenticate, update store, emit "login" event
 *   register(data)      — create account + auto-login, emit "login" event
 *   logout()            — revoke session, clear store, emit "logout" event
 *
 * Error:
 *   error — the last ApiError from a failed auth action (null if none)
 *
 * Usage:
 *   const { user, isAuthenticated, isLoading, login, logout, error } = useAuth();
 *
 *   if (isLoading) return <Spinner />;
 *   if (!isAuthenticated) redirect(ROUTES.LOGIN);
 *
 *   await login({ email, password }); // throws ApiError on failure
 */

"use client";

import { useAuthStore } from "@/store";
import { useAuthContext } from "@/components/providers/AuthProvider";
import type { ApiError } from "@/lib/api";
import type { LoginRequest, RegisterRequest, UserResponse } from "@/lib/types";

// ---------------------------------------------------------------------------
// Return type
// ---------------------------------------------------------------------------

export interface UseAuthReturn {
  /** The currently authenticated user profile, or null if not logged in. */
  user: UserResponse | null;

  /** True when a valid, confirmed session exists. */
  isAuthenticated: boolean;

  /**
   * True during initial session hydration.
   * Render a loading state until this is false — do not redirect
   * prematurely while the session check is in progress.
   */
  isLoading: boolean;

  /**
   * The last auth error from a failed login/register call.
   * null if no error has occurred or after a successful action.
   */
  error: ApiError | null;

  /**
   * Authenticate with email + password.
   * On success: updates store, emits "login" event.
   * On failure: throws ApiError (check .code for specific error type).
   */
  login(credentials: LoginRequest): Promise<void>;

  /**
   * Register a new account. Backend auto-issues tokens.
   * On success: user is immediately authenticated, emits "login" event.
   * On failure: throws ApiError (409 = email taken, 422 = validation error).
   */
  register(data: RegisterRequest): Promise<void>;

  /**
   * Revoke the current session.
   * Always clears local state regardless of network outcome.
   * On completion: emits "logout" event.
   */
  logout(): Promise<void>;
}

// ---------------------------------------------------------------------------
// Hook
// ---------------------------------------------------------------------------

/**
 * Primary authentication hook.
 *
 * Must be used inside <AuthProvider> (provided via <Providers> in root layout).
 * State is read from the Zustand store (synchronous).
 * Actions are provided by AuthProvider (async).
 */
export function useAuth(): UseAuthReturn {
  // Read state from the Zustand store — synchronous, no context needed.
  const { user, isAuthenticated, isLoading } = useAuthStore();

  // Read actions from AuthProvider context.
  const { login, register, logout, error } = useAuthContext();

  return {
    user: user as UserResponse | null,
    isAuthenticated,
    isLoading,
    error,
    login,
    register,
    logout,
  };
}
