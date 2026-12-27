/**
 * In-memory access token store.
 *
 * The access token is a short-lived JWT (30 minutes).
 * It is NEVER stored in localStorage, sessionStorage, or cookies.
 * It lives only in this module's closure — lost on page reload (expected).
 *
 * On page reload, AuthProvider calls /auth/refresh (using the httpOnly
 * cookie) to obtain a fresh access token and repopulate this store.
 *
 * Security rationale:
 *   - In-memory storage cannot be read by XSS scripts that inject
 *     code into the page via compromised third-party scripts.
 *   - The 30-minute lifetime limits the damage window if the token is
 *     somehow exfiltrated (e.g., via network interception).
 *   - Refresh tokens are in the httpOnly cookie — JS never touches them.
 *
 * Usage:
 *   import { tokenStorage } from "@/lib/auth";
 *   tokenStorage.setAccessToken(token);
 *   const token = tokenStorage.getAccessToken(); // null if not set
 *   tokenStorage.clearAccessToken();
 */

// Module-level variable — not exported, not enumerable, not accessible
// from outside this module.
let _accessToken: string | null = null;

export const tokenStorage = {
  /**
   * Retrieve the current in-memory access token.
   * Returns null if not set (page reload, before refresh completes).
   */
  getAccessToken(): string | null {
    return _accessToken;
  },

  /**
   * Store a new access token.
   * Called after successful login, register, or token refresh.
   */
  setAccessToken(token: string): void {
    _accessToken = token;
  },

  /**
   * Clear the stored access token.
   * Called on logout or session expiry.
   */
  clearAccessToken(): void {
    _accessToken = null;
  },

  /**
   * Check whether an access token is currently held.
   */
  hasAccessToken(): boolean {
    return _accessToken !== null;
  },
} as const;
