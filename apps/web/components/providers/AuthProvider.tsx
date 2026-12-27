/**
 * AuthProvider — authentication lifecycle owner.
 *
 * This component is the SOLE authority for auth state. It:
 *   1. Hydrates the session on mount (refresh → me)
 *   2. Exposes login / logout / register actions to the app
 *   3. Writes auth state to the Zustand store (nothing else writes to it)
 *   4. Emits auth events (nothing else emits auth events)
 *
 * Hydration sequence on application start:
 *   ┌─ AuthProvider mounts (isLoading: true)
 *   │
 *   ├─ POST /auth/refresh  (browser sends httpOnly cookie automatically)
 *   │     ├─ 200 → access token stored in memory
 *   │     │   └─ GET /auth/me
 *   │     │         ├─ 200 → setUser(user) → isAuthenticated: true
 *   │     │         └─ error → clearUser() → isAuthenticated: false
 *   │     └─ 401 → clearUser() → isAuthenticated: false
 *   │
 *   └─ isLoading: false
 *
 * Auth ownership rules:
 *   - Only this file calls authStore.setUser() or authStore.clearUser()
 *   - Only this file calls authEvents.emit()
 *   - Components read state via useAuth() — never from the store directly
 *   - Tests inject a custom authService via the authService prop
 */

"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  type ReactNode,
} from "react";
import { useRouter, usePathname } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { authEvents } from "@/lib/auth";
import { useAuthStore } from "@/store";
import { authService as defaultAuthService } from "@/services/auth.service";
import type { AuthService } from "@/services/auth.service";
import type { ApiError } from "@/lib/api";
import { isApiError, normalizeApiError } from "@/lib/api";
import type { LoginRequest, RegisterRequest, UserResponse } from "@/lib/types";
import { ROUTES, ROUTE_META } from "@/routes";

// ---------------------------------------------------------------------------
// Context shape
// ---------------------------------------------------------------------------

interface AuthContextValue {
  /** Login with email + password. Updates store + emits "login" event. */
  login(credentials: LoginRequest): Promise<void>;
  /**
   * Register a new account. Backend auto-issues tokens so the user is
   * immediately authenticated — no second login call needed.
   */
  register(data: RegisterRequest): Promise<void>;
  /** Revoke session, clear store, emit "logout" event. */
  logout(): Promise<void>;
  /** The last auth error, if any. Cleared on next successful auth action. */
  error: ApiError | null;
}

const AuthContext = createContext<AuthContextValue | null>(null);

// ---------------------------------------------------------------------------
// Internal hook — access context value
// ---------------------------------------------------------------------------

export function useAuthContext(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuthContext must be used inside <AuthProvider>");
  }
  return ctx;
}

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

export interface AuthProviderProps {
  children: ReactNode;
  /**
   * Inject a custom AuthService implementation.
   * Defaults to the production authService.
   * Useful for tests that need to mock auth behavior.
   */
  authService?: AuthService;
}

// ---------------------------------------------------------------------------
// Provider
// ---------------------------------------------------------------------------

export function AuthProvider({
  children,
  authService = defaultAuthService,
}: AuthProviderProps) {
  const { setUser, clearUser, setLoading } = useAuthStore();
  const router = useRouter();
  const pathname = usePathname();
  const queryClient = useQueryClient();

  // Track last auth error for the useAuth hook to expose.
  // useRef so it doesn't trigger re-renders on its own.
  const errorRef = useRef<ApiError | null>(null);

  // ---------------------------------------------------------------------------
  // Session hydration on mount
  // Required sequence: refresh() → me() → setUser / clearUser
  // ---------------------------------------------------------------------------

  useEffect(() => {
    let cancelled = false;

    async function hydrateSession(): Promise<void> {
      setLoading(true);

      try {
        // Step 1: Refresh access token from httpOnly cookie.
        // If cookie is absent or expired, this throws → catch clears session.
        await authService.refresh();

        if (cancelled) return;

        try {
          // Step 2: Fetch the current user's profile.
          // me() now returns null only on 401; throws on network/5xx errors.
          const user = await authService.me();

          if (cancelled) return;

          if (user) {
            setUser(user as UserResponse);
          } else {
            // 401 from /auth/me after a successful refresh is contradictory.
            // Treat as genuinely unauthenticated.
            clearUser();
          }
        } catch {
          // me() threw a transient error (network, 5xx) after a successful
          // refresh. The session is likely valid — clear loading but don't
          // wipe the auth state so the user isn't incorrectly redirected.
          // The user will see a skeleton → and a fresh check on next visit.
        }
      } catch {
        // refresh() failed — no valid session (expired or absent cookie).
        if (!cancelled) {
          clearUser();
          // P2: clear stale query data and redirect to login on protected routes.
          // Without this, the user is left stranded on a protected page with
          // isAuthenticated=false and an empty skeleton state.
          // Public routes (login, register, /) are unaffected — this only
          // fires when the user was already on a route that requires auth.
          queryClient.clear();
          const currentMeta = ROUTE_META[pathname];
          const isProtectedPath =
            currentMeta?.requiresAuth ||
            pathname.startsWith("/trips/") ||
            pathname === "/trips";
          if (isProtectedPath) {
            const loginUrl = new URL(ROUTES.LOGIN, window.location.origin);
            loginUrl.searchParams.set("returnUrl", pathname);
            router.push(loginUrl.pathname + loginUrl.search);
          }
        }
      } finally {
        // Always clear loading, even if cancelled mid-flight.
        // This prevents isLoading from staying true if the component
        // unmounts before hydration completes.
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    // Skip the discarded Strict Mode mount before rotating the session cookie.
    void Promise.resolve().then(() => {
      if (!cancelled) return hydrateSession();
    });

    return () => {
      cancelled = true;
    };
    // Intentionally empty deps — run once on mount only.
    // authService is stable (either the singleton or an injected mock).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // ---------------------------------------------------------------------------
  // Login action
  // ---------------------------------------------------------------------------

  const login = useCallback(
    async (credentials: LoginRequest): Promise<void> => {
      errorRef.current = null;
      try {
        // authService.login stores the access token in memory.
        await authService.login(credentials);
        // Fetch user profile to populate the store.
        // If me() throws a transient error, login still succeeded — don't
        // surface a false login failure. The user will be authenticated and
        // the profile will hydrate on the next request.
        try {
          const user = await authService.me();
          if (user) {
            setUser(user as UserResponse);
            authEvents.emit({ type: "login", userId: user.id });
          }
        } catch {
          // me() failed transiently after successful login.
          // The access token is stored; session is valid.
          // Emit login event without userId — store will be populated later.
          authEvents.emit({ type: "login" });
        }
      } catch (err) {
        errorRef.current = normalizeApiError(err);
        throw errorRef.current;
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [authService],
  );

  // ---------------------------------------------------------------------------
  // Register action
  // ---------------------------------------------------------------------------

  const register = useCallback(
    async (data: RegisterRequest): Promise<void> => {
      errorRef.current = null;
      try {
        // Backend returns tokens on register — authService.register stores
        // the access token and returns the full RegisterResponse.
        const response = await authService.register(data);
        // Auto-login: set user from the register response directly.
        setUser(response.user as UserResponse);
        authEvents.emit({ type: "login", userId: response.user.id });
      } catch (err) {
        errorRef.current = normalizeApiError(err);
        throw errorRef.current;
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [authService],
  );

  // ---------------------------------------------------------------------------
  // Logout action
  // ---------------------------------------------------------------------------

  const logout = useCallback(
    async (): Promise<void> => {
      errorRef.current = null;
      try {
        await authService.logout();
      } catch {
        // Network failures during logout are silently consumed.
        // Local session cleanup must always succeed regardless of network state.
      } finally {
        // Always clear local state, even if the network call fails.
        clearUser();
        // Clear all React Query cached data so stale trips/profile are not
        // served to the next authenticated user or shown post-logout.
        queryClient.clear();
        authEvents.emit({ type: "logout", reason: "user_initiated" });
        // Navigate to login — the user's session is gone and they should not
        // remain on a page that requires authentication.
        router.push(ROUTES.LOGIN);
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [authService, router, queryClient],
  );

  // ---------------------------------------------------------------------------
  // Subscribe to session_expired events from the axios interceptor.
  // When the interceptor fails to refresh (e.g. revoked token), clear state.
  // ---------------------------------------------------------------------------

  useEffect(() => {
    const onSessionExpired = () => {
      clearUser();
      // Clear React Query cache so stale data isn't served after re-login.
      queryClient.clear();

      // Redirect to login on any protected route.
      // ROUTE_META covers static routes; /trips/* is a protected subtree
      // handled by the middleware's prefix match — mirror that here.
      const meta = ROUTE_META[pathname];
      const isProtectedPath =
        meta?.requiresAuth ||
        pathname.startsWith("/trips/") ||
        pathname === "/trips";
      if (isProtectedPath) {
        const loginUrl = new URL(ROUTES.LOGIN, window.location.origin);
        loginUrl.searchParams.set("returnUrl", pathname);
        router.push(loginUrl.pathname + loginUrl.search);
      }
    };
    authEvents.on("session_expired", onSessionExpired);
    return () => {
      authEvents.off("session_expired", onSessionExpired);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pathname, router, queryClient]);

  // ---------------------------------------------------------------------------
  // Context value — stable reference
  // ---------------------------------------------------------------------------

  const contextValue = useMemo<AuthContextValue>(
    () => ({
      login,
      register,
      logout,
      get error() {
        return errorRef.current;
      },
    }),
    [login, register, logout],
  );

  return (
    <AuthContext.Provider value={contextValue}>
      {children}
    </AuthContext.Provider>
  );
}
