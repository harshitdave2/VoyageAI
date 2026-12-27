/**
 * Route utilities tests.
 *
 * Verifies ROUTES constants are stable and path builder functions
 * produce correct output.
 */

import { describe, it, expect } from "vitest";
import { ROUTES, buildTripPath, buildGeneratePath, buildItineraryPath, buildStreamUrl } from "@/routes/paths";
import { getRouteMeta } from "@/routes/meta";

describe("ROUTES constants", () => {
  it("ROOT is /", () => expect(ROUTES.ROOT).toBe("/"));
  it("LOGIN is /login", () => expect(ROUTES.LOGIN).toBe("/login"));
  it("REGISTER is /register", () => expect(ROUTES.REGISTER).toBe("/register"));
  it("DASHBOARD is /dashboard", () => expect(ROUTES.DASHBOARD).toBe("/dashboard"));
  it("PLAN is /plan", () => expect(ROUTES.PLAN).toBe("/plan"));
  it("PROFILE is /profile", () => expect(ROUTES.PROFILE).toBe("/profile"));
});

describe("buildTripPath", () => {
  it("builds correct path", () => {
    expect(buildTripPath("abc-123")).toBe("/trips/abc-123");
  });
});

describe("buildGeneratePath", () => {
  it("builds correct generation path", () => {
    expect(buildGeneratePath("trip-456")).toBe("/trips/trip-456/generate");
  });
});

describe("buildItineraryPath", () => {
  it("builds correct itinerary path", () => {
    expect(buildItineraryPath("trip-1", "itin-2")).toBe("/trips/trip-1/itinerary/itin-2");
  });
});

describe("buildStreamUrl", () => {
  it("builds correct SSE URL", () => {
    expect(buildStreamUrl("trip-1", "http://localhost:8000"))
      .toBe("http://localhost:8000/api/v1/trips/trip-1/generate");
  });
});

describe("getRouteMeta", () => {
  it("returns correct meta for DASHBOARD", () => {
    const meta = getRouteMeta("/dashboard");
    expect(meta.requiresAuth).toBe(true);
    expect(meta.isPublic).toBe(false);
    expect(meta.title).toContain("Trips");
  });

  it("returns correct meta for LOGIN", () => {
    const meta = getRouteMeta("/login");
    expect(meta.requiresAuth).toBe(false);
    expect(meta.isPublic).toBe(true);
  });

  it("returns safe fallback for unknown paths", () => {
    const meta = getRouteMeta("/some/unknown/route");
    expect(meta.title).toBe("VoyageAI");
    expect(meta.requiresAuth).toBe(false);
  });
});
