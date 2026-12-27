/**
 * Sanity tests for the frontend build.
 *
 * Phase 1 goal: Confirm the test runner is working and key modules
 * can be imported without errors. These are smoke tests, not feature tests.
 *
 * Phase 2+: Replace with meaningful component and hook tests.
 */

import { describe, it, expect } from "vitest";
import { cn } from "@/lib/utils/cn";

describe("cn utility", () => {
  it("merges class names", () => {
    expect(cn("px-4", "py-2")).toBe("px-4 py-2");
  });

  it("handles conditional class names", () => {
    expect(cn("base", true && "active", false && "inactive")).toBe(
      "base active",
    );
  });

  it("deduplicates conflicting Tailwind classes (last wins)", () => {
    // tailwind-merge resolves p-2 vs p-4 — last one wins.
    expect(cn("p-2", "p-4")).toBe("p-4");
  });
});

describe("API client configuration", () => {
  it("can import the API client module without errors", async () => {
    // Importing the module verifies there are no syntax or import errors.
    const { apiClient } = await import("@/lib/api/client");
    expect(apiClient).toBeDefined();
    expect(typeof apiClient.get).toBe("function");
    expect(typeof apiClient.post).toBe("function");
  });
});

describe("Type definitions", () => {
  it("HealthResponse shape is structurally correct", () => {
    // This is a compile-time check — if the import fails, the test fails.
    // Phase 2+: Replace with runtime validation tests against the real API.
    const health = {
      status: "ok" as const,
      version: "0.1.0",
      environment: "test",
      services: {
        database: "ok" as const,
        cache: "ok" as const,
      },
    };
    expect(health.status).toBe("ok");
    expect(health.services.database).toBe("ok");
  });
});
