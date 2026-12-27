/**
 * Route metadata.
 *
 * Associates each route with display metadata and auth requirements.
 * Used by:
 *   - Layout components (page title, breadcrumbs)
 *   - Middleware (auth guard — Phase 9B)
 *   - Navigation components (active state, descriptions)
 *
 * Phase 9B: middleware.ts reads `requiresAuth` to gate protected routes.
 */

import { ROUTES } from "./paths";

// ---------------------------------------------------------------------------
// RouteMeta interface
// ---------------------------------------------------------------------------

export interface RouteMeta {
  /** Display title for this route (used in <title> and breadcrumbs). */
  title: string;
  /** SEO meta description. */
  description: string;
  /** Whether this route requires an authenticated session. */
  requiresAuth: boolean;
  /** Whether this route is accessible to authenticated users only (hides login nav). */
  isPublic: boolean;
}

// ---------------------------------------------------------------------------
// Route metadata map
// ---------------------------------------------------------------------------

export const ROUTE_META: Record<string, RouteMeta> = {
  [ROUTES.ROOT]: {
    title: "VoyageAI — AI-Powered Travel Planning",
    description:
      "Plan your perfect Indian journey with AI-powered recommendations.",
    requiresAuth: false,
    isPublic: true,
  },
  [ROUTES.LOGIN]: {
    title: "Sign In",
    description: "Sign in to your VoyageAI account.",
    requiresAuth: false,
    isPublic: true,
  },
  [ROUTES.REGISTER]: {
    title: "Create Account",
    description: "Create your free VoyageAI account and start planning.",
    requiresAuth: false,
    isPublic: true,
  },
  [ROUTES.DASHBOARD]: {
    title: "My Trips",
    description: "View and manage your planned journeys.",
    requiresAuth: true,
    isPublic: false,
  },
  [ROUTES.PLAN]: {
    title: "Plan a Trip",
    description: "Use AI to plan your next Indian adventure.",
    requiresAuth: true,
    isPublic: false,
  },
  [ROUTES.PROFILE]: {
    title: "Profile",
    description: "Manage your account and preferences.",
    requiresAuth: true,
    isPublic: false,
  },
};

/** Returns the RouteMeta for a given path, or a safe fallback. */
export function getRouteMeta(path: string): RouteMeta {
  return (
    ROUTE_META[path] ?? {
      title: "VoyageAI",
      description: "",
      requiresAuth: false,
      isPublic: false,
    }
  );
}
