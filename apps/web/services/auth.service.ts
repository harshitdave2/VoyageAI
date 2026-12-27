/**
 * AuthService — production implementation.
 *
 * All authentication operations against the FastAPI backend.
 * This is the only module that calls auth API endpoints.
 *
 * Token strategy:
 *   - access_token: stored in memory via tokenStorage (never persisted).
 *     Lost on page reload — restored by calling refresh() first.
 *   - refresh_token: stored ONLY in the httpOnly cookie set by the backend.
 *     JavaScript never reads or writes the refresh token value.
 *     Browser sends the cookie automatically on all /api/v1/auth/* requests.
 *
 * Error handling:
 *   All methods throw ApiError (normalizeApiError applied in apiPost/apiGet).
 *   Callers should catch ApiError and inspect .code for error type.
 *
 * @see lib/auth/token-storage.ts — access token memory store
 * @see lib/api/client.ts — axios interceptors that inject the Bearer token
 */

import { apiGet, apiPost, isApiError } from "@/lib/api";
import { tokenStorage } from "@/lib/auth";
import type {
  LoginRequest,
  RegisterRequest,
  RegisterResponse,
  TokenResponse,
  UserResponse,
} from "@/lib/types";

// ---------------------------------------------------------------------------
// Interface (unchanged from Phase 9A — only implementation changes)
// ---------------------------------------------------------------------------

export interface AuthService {
  /**
   * Authenticate with email + password.
   * Stores the returned access token in memory.
   * Returns the full TokenResponse for the caller to use if needed.
   */
  login(credentials: LoginRequest): Promise<TokenResponse>;

  /**
   * Create a new account.
   * Backend auto-issues tokens — stores access token in memory.
   * Returns the RegisterResponse (includes user + tokens).
   * Caller (AuthProvider) should call setUser() after.
   */
  register(data: RegisterRequest): Promise<RegisterResponse>;

  /**
   * Revoke the current session.
   * Backend clears the httpOnly cookie.
   * Clears the in-memory access token.
   * Safe to call if no session is active (idempotent).
   */
  logout(): Promise<void>;

  /**
   * Exchange the httpOnly refresh token cookie for a new access token.
   * Backend reads the cookie automatically — no token value needed from JS.
   * Called by AuthProvider on mount and by the 401 interceptor.
   * Returns TokenResponse so callers can confirm the new access token.
   */
  refresh(): Promise<TokenResponse>;

  /**
   * Fetch the current user's profile from /auth/me.
   * Requires a valid access token in memory (call refresh() first on reload).
   * Returns null if unauthenticated (401).
   */
  me(): Promise<UserResponse | null>;
}

// ---------------------------------------------------------------------------
// Implementation
// ---------------------------------------------------------------------------

/**
 * Production AuthService implementation.
 * Uses the centralized API layer (apiGet/apiPost) — never raw fetch/axios.
 */
export const authService: AuthService = {
  async login(credentials: LoginRequest): Promise<TokenResponse> {
    const data = await apiPost<TokenResponse>("/auth/login", credentials);
    // Store the short-lived access token in memory only.
    tokenStorage.setAccessToken(data.access_token);
    return data;
  },

  async register(data: RegisterRequest): Promise<RegisterResponse> {
    const response = await apiPost<RegisterResponse>("/auth/register", data);
    // Backend auto-issues tokens on registration — store immediately.
    tokenStorage.setAccessToken(response.access_token);
    return response;
  },

  async logout(): Promise<void> {
    try {
      // POST with empty body — backend reads the httpOnly cookie.
      // This clears the cookie server-side and revokes the refresh token.
      await apiPost<void>("/auth/logout", {});
    } catch {
      // Network failures on logout are intentionally swallowed.
      // The local session is cleared regardless — a failed network call
      // does not mean the user should remain "logged in" locally.
    } finally {
      // Always clear in-memory token.
      tokenStorage.clearAccessToken();
    }
  },

  async refresh(): Promise<TokenResponse> {
    // POST with empty body — backend reads the httpOnly cookie automatically.
    // withCredentials: true on the axios client ensures the cookie is sent.
    const data = await apiPost<TokenResponse>("/auth/refresh", {});
    // Repopulate the in-memory access token from the fresh response.
    tokenStorage.setAccessToken(data.access_token);
    return data;
  },

  async me(): Promise<UserResponse | null> {
    try {
      return await apiGet<UserResponse>("/auth/me");
    } catch (err) {
      // Return null ONLY on 401 (genuinely unauthenticated).
      // Rethrow all other errors (network, 5xx) so hydrateSession can
      // decide whether to clear the session or treat it as transient.
      if (isApiError(err) && err.code === "unauthorized") {
        return null;
      }
      throw err;
    }
  },
};

export type { UserResponse as UserProfile };
