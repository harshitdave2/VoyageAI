/**
 * Route constants and path builder tests.
 *
 * Verifies the routing layer contract:
 *   - ROUTES constants are defined and stable
 *   - Path builders produce correct URLs
 *   - getRouteMeta returns correct metadata per route
 *   - Protected routes have requiresAuth: true
 *   - Public routes have requiresAuth: false
 */

import { describe, it, expect } from "vitest";
import { ROUTES, buildTripPath, buildGeneratePath, buildItineraryPath, buildStreamUrl } from "@/routes/paths";
import { ROUTE_META, getRouteMeta } from "@/routes/meta";

// ---------------------------------------------------------------------------
// ROUTES constants
// ---------------------------------------------------------------------------

describe("ROUTES constants", () => {
  it("defines a root path", () => {
    expect(ROUTES.ROOT).toBe("/");
  });

  it("defines public auth paths", () => {
    expect(ROUTES.LOGIN).toBe("/login");
    expect(ROUTES.REGISTER).toBe("/register");
  });

  it("defines protected app paths", () => {
    expect(ROUTES.DASHBOARD).toBe("/dashboard");
    expect(ROUTES.PLAN).toBe("/plan");
    expect(ROUTES.PROFILE).toBe("/profile");
  });
});

// ---------------------------------------------------------------------------
// Path builder functions
// ---------------------------------------------------------------------------

describe("buildTripPath", () => {
  it("returns /trips/{tripId}", () => {
    expect(buildTripPath("trip-123")).toBe("/trips/trip-123");
  });

  it("handles UUID-style IDs", () => {
    const uuid = "550e8400-e29b-41d4-a716-446655440000";
    expect(buildTripPath(uuid)).toBe(`/trips/${uuid}`);
  });
});

describe("buildGeneratePath", () => {
  it("returns /trips/{tripId}/generate", () => {
    expect(buildGeneratePath("trip-456")).toBe("/trips/trip-456/generate");
  });
});

describe("buildItineraryPath", () => {
  it("returns /trips/{tripId}/itinerary/{itineraryId}", () => {
    expect(buildItineraryPath("trip-1", "itin-1")).toBe(
      "/trips/trip-1/itinerary/itin-1",
    );
  });
});

describe("buildStreamUrl", () => {
  it("combines apiBase with the generate path", () => {
    expect(buildStreamUrl("trip-789", "http://localhost:8000")).toBe(
      "http://localhost:8000/api/v1/trips/trip-789/generate",
    );
  });

  it("works with a production base URL", () => {
    expect(buildStreamUrl("trip-abc", "https://api.voyageai.io")).toBe(
      "https://api.voyageai.io/api/v1/trips/trip-abc/generate",
    );
  });
});

// ---------------------------------------------------------------------------
// Route metadata
// ---------------------------------------------------------------------------

describe("ROUTE_META", () => {
  it("root route is public and does not require auth", () => {
    const meta = ROUTE_META[ROUTES.ROOT];
    expect(meta).toBeDefined();
    expect(meta.requiresAuth).toBe(false);
    expect(meta.isPublic).toBe(true);
  });

  it("login route is public and does not require auth", () => {
    const meta = ROUTE_META[ROUTES.LOGIN];
    expect(meta.requiresAuth).toBe(false);
    expect(meta.isPublic).toBe(true);
  });

  it("register route is public and does not require auth", () => {
    const meta = ROUTE_META[ROUTES.REGISTER];
    expect(meta.requiresAuth).toBe(false);
    expect(meta.isPublic).toBe(true);
  });

  it("dashboard requires auth", () => {
    const meta = ROUTE_META[ROUTES.DASHBOARD];
    expect(meta.requiresAuth).toBe(true);
    expect(meta.isPublic).toBe(false);
  });

  it("plan requires auth", () => {
    const meta = ROUTE_META[ROUTES.PLAN];
    expect(meta.requiresAuth).toBe(true);
    expect(meta.isPublic).toBe(false);
  });

  it("profile requires auth", () => {
    const meta = ROUTE_META[ROUTES.PROFILE];
    expect(meta.requiresAuth).toBe(true);
    expect(meta.isPublic).toBe(false);
  });

  it("all routes have title and description", () => {
    for (const [path, meta] of Object.entries(ROUTE_META)) {
      expect(meta.title, `${path} title`).toBeTruthy();
      expect(meta.description, `${path} description`).toBeTruthy();
    }
  });
});

describe("getRouteMeta", () => {
  it("returns meta for a known route", () => {
    const meta = getRouteMeta(ROUTES.DASHBOARD);
    expect(meta.title).toBeTruthy();
    expect(meta.requiresAuth).toBe(true);
  });

  it("returns a safe fallback for an unknown path", () => {
    const meta = getRouteMeta("/unknown-path-xyz");
    expect(meta.title).toBe("VoyageAI");
    expect(meta.requiresAuth).toBe(false);
  });
});
