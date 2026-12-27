/**
 * Route path constants.
 *
 * All navigation in the application must use these constants, never
 * hardcode strings like "/dashboard". This ensures:
 *   - Rename-safe refactoring (change here, fix everywhere)
 *   - Type-checked navigation in tests
 *   - Single source of truth for route structure
 *
 * Usage:
 *   import { ROUTES } from "@/routes";
 *   router.push(ROUTES.DASHBOARD);
 *   href={ROUTES.buildTripPath(trip.id)}
 */

// ---------------------------------------------------------------------------
// Static routes
// ---------------------------------------------------------------------------

export const ROUTES = {
  // Public
  ROOT:       "/",
  LOGIN:      "/login",
  REGISTER:   "/register",

  // Authenticated
  DASHBOARD:  "/dashboard",
  PLAN:       "/plan",
  PROFILE:    "/profile",

  // Dynamic (use builder functions below)
  TRIP:       "/trips",         // base — do not use directly
  ITINERARY:  "/itinerary",     // base — do not use directly
} as const;

export type Route = (typeof ROUTES)[keyof typeof ROUTES];

// ---------------------------------------------------------------------------
// Dynamic path builders
// ---------------------------------------------------------------------------

/** Build the URL for a specific trip detail page. */
export function buildTripPath(tripId: string): string {
  return `/trips/${tripId}`;
}

/** Build the URL for a specific itinerary generation stream page. */
export function buildGeneratePath(tripId: string): string {
  return `/trips/${tripId}/generate`;
}

/** Build the URL for viewing a completed itinerary. */
export function buildItineraryPath(tripId: string, itineraryId: string): string {
  return `/trips/${tripId}/itinerary/${itineraryId}`;
}

/** Build the SSE stream URL for a trip generation event. */
export function buildStreamUrl(tripId: string, apiBase: string): string {
  return `${apiBase}/api/v1/trips/${tripId}/generate`;
}
