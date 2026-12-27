/**
 * Next.js Edge Middleware — Layer 1 route protection.
 *
 * Runs on the Edge Runtime before any React component renders.
 * This is a COARSE GATE — a fast heuristic to prevent unauthenticated
 * users from receiving protected page HTML.
 *
 * ⚠️  This middleware does NOT confirm whether the refresh token is still
 *     valid. It only checks for cookie PRESENCE. AuthProvider is the
 *     final authority — it confirms session validity by calling the API.
 *
 * Two-layer protection model:
 *   Layer 1 (this file):
 *     - Cookie present  → allow through to page
 *     - Cookie absent   → redirect to /login?returnUrl=<path>
 *   Layer 2 (AuthProvider):
 *     - Calls /auth/refresh on mount
 *     - On failure: clears store → protected layouts redirect to /login
 *
 * Protected route (requiresAuth: true):
 *   No cookie  → redirect /login?returnUrl=<original>
 *   Has cookie → allow (AuthProvider validates on mount)
 *
 * Public auth route (isPublic: true, e.g. /login, /register):
 *   Has cookie → redirect /dashboard (already logged in)
 *   No cookie  → allow
 *
 * Return URL preservation:
 *   When redirecting to /login from a protected route, the original path
 *   is carried as `?returnUrl=<path>` so the login page can redirect
 *   back after successful authentication.
 */

import { NextResponse, type NextRequest } from "next/server";
import { ROUTES, ROUTE_META, type RouteMeta } from "@/routes";
import { SESSION_COOKIE_NAME } from "@/config";

// ---------------------------------------------------------------------------
// Route meta resolution (P4: prefix-based protection)
// ---------------------------------------------------------------------------

/**
 * Protected path prefixes — routes under the (app) route group.
 *
 * Any path that equals or starts with one of these prefixes requires an
 * authenticated session. Adding new pages under these prefixes automatically
 * inherits protection without requiring a ROUTE_META entry.
 *
 * Extend this list when a new top-level protected section is introduced.
 */
const PROTECTED_PREFIXES = ["/dashboard", "/plan", "/profile", "/trips"];

/**
 * Public auth path prefixes — routes under the (auth) route group.
 *
 * Authenticated users visiting these paths are redirected to /dashboard.
 */
const PUBLIC_AUTH_PREFIXES = ["/login", "/register"];

/**
 * Resolve route metadata for a given pathname.
 *
 * Resolution priority:
 *   1. Exact match in ROUTE_META (statically registered routes).
 *   2. Protected prefix match (dynamic sub-routes under a protected section).
 *   3. Public auth prefix match.
 *   4. Safe default — neither protected nor a public-auth redirect.
 *
 * This replaces the previous ad-hoc `if (pathname.startsWith("/trips/"))`
 * pattern with a declarative, extensible structure.
 */
function resolveRouteMeta(pathname: string): RouteMeta {
  // 1. Exact match.
  const exact = ROUTE_META[pathname];
  if (exact) return exact;

  // 2. Protected prefix match.
  if (
    PROTECTED_PREFIXES.some(
      (p) => pathname === p || pathname.startsWith(p + "/"),
    )
  ) {
    return { requiresAuth: true, isPublic: false, title: "", description: "" };
  }

  // 3. Public auth prefix match.
  if (
    PUBLIC_AUTH_PREFIXES.some(
      (p) => pathname === p || pathname.startsWith(p + "/"),
    )
  ) {
    return { requiresAuth: false, isPublic: true, title: "", description: "" };
  }

  // 4. Safe default: allow through, no auth enforcement.
  return { requiresAuth: false, isPublic: false, title: "", description: "" };
}

export function middleware(request: NextRequest): NextResponse {
  const { pathname } = request.nextUrl;

  // Resolve metadata using the prefix-aware helper.
  // Dynamic routes (e.g. /trips/[id]/generate) are covered by prefix matching
  // without needing an explicit ROUTE_META entry.
  const meta = resolveRouteMeta(pathname);

  const hasSession = Boolean(request.cookies.get(SESSION_COOKIE_NAME)?.value);

  // --- Protected route: user must have a session ---
  if (meta.requiresAuth && !hasSession) {
    const loginUrl = new URL(ROUTES.LOGIN, request.url);
    // Preserve the original destination so login can redirect back.
    if (pathname !== ROUTES.LOGIN) {
      loginUrl.searchParams.set("returnUrl", pathname);
    }
    return NextResponse.redirect(loginUrl);
  }

  // --- Public auth route: already-sessioned users go to dashboard ---
  if (meta.isPublic && hasSession) {
    // Avoid redirect loop: only redirect if not already going to dashboard.
    if (pathname !== ROUTES.DASHBOARD) {
      return NextResponse.redirect(new URL(ROUTES.DASHBOARD, request.url));
    }
  }

  // --- All other cases: allow the request to proceed ---
  return NextResponse.next();
}

/**
 * Matcher configuration.
 *
 * Only run middleware on app routes — skip static assets, API proxy
 * routes, and Next.js internals to keep the Edge runtime overhead minimal.
 *
 * Excluded automatically:
 *   /_next/static/...  — static assets
 *   /_next/image/...   — image optimization
 *   /favicon.ico       — favicon
 *   /api/...           — API proxy (if any)
 */
export const config = {
  matcher: [
    /*
     * Match all request paths EXCEPT:
     *   - _next/static (static files)
     *   - _next/image (image optimization)
     *   - favicon.ico
     *   - Files with an extension (images, fonts, etc.)
     */
    "/((?!_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp|ico|woff2?)$).*)",
  ],
};
