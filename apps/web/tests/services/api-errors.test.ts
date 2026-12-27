/**
 * API error normalization tests.
 *
 * Verifies the core error contract: any value thrown by the API layer
 * is always normalized to an `ApiError` with the correct code, status,
 * and detail fields.
 *
 * This test file covers the most critical cross-cutting concern in the
 * frontend architecture — consistent, typed error handling.
 */

import { describe, it, expect } from "vitest";
import {
  ApiError,
  normalizeApiError,
  isApiError,
  type ApiErrorCode,
} from "@/lib/api/errors";

// ---------------------------------------------------------------------------
// ApiError class
// ---------------------------------------------------------------------------

describe("ApiError", () => {
  it("is an instance of Error", () => {
    const err = new ApiError("test", "not_found", 404);
    expect(err).toBeInstanceOf(Error);
  });

  it("sets name to ApiError", () => {
    const err = new ApiError("test", "bad_request", 400);
    expect(err.name).toBe("ApiError");
  });

  it("exposes code, status, message properties", () => {
    const err = new ApiError("Not found", "not_found", 404);
    expect(err.code).toBe("not_found");
    expect(err.status).toBe(404);
    expect(err.message).toBe("Not found");
  });

  it("has null detail by default", () => {
    const err = new ApiError("error", "unknown", 0);
    expect(err.detail).toBeNull();
  });

  it("stores structured detail array", () => {
    const detail = [{ loc: ["body", "email"], msg: "Invalid email", type: "value_error" }];
    const err = new ApiError("Validation failed", "validation", 422, detail);
    expect(err.detail).toEqual(detail);
  });

  describe("getFieldErrors()", () => {
    it("returns empty object when detail is null", () => {
      const err = new ApiError("error", "unknown", 0, null);
      expect(err.getFieldErrors()).toEqual({});
    });

    it("returns empty object when detail is a string", () => {
      const err = new ApiError("error", "bad_request", 400, "Bad input");
      expect(err.getFieldErrors()).toEqual({});
    });

    it("maps loc array to field.path format", () => {
      const detail = [
        { loc: ["body", "email"], msg: "Invalid email", type: "value_error" },
        { loc: ["body", "password"], msg: "Too short", type: "value_error" },
      ];
      const err = new ApiError("Validation", "validation", 422, detail);
      expect(err.getFieldErrors()).toEqual({
        email: "Invalid email",
        password: "Too short",
      });
    });
  });

  describe("hasFieldErrors", () => {
    it("is false when detail is null", () => {
      const err = new ApiError("error", "unknown", 0, null);
      expect(err.hasFieldErrors).toBe(false);
    });

    it("is true when detail is a non-empty array", () => {
      const err = new ApiError("error", "validation", 422, [
        { loc: ["body", "email"], msg: "Invalid", type: "value_error" },
      ]);
      expect(err.hasFieldErrors).toBe(true);
    });
  });
});

// ---------------------------------------------------------------------------
// normalizeApiError
// ---------------------------------------------------------------------------

describe("normalizeApiError", () => {
  it("passes through an existing ApiError unchanged", () => {
    const original = new ApiError("already normalized", "not_found", 404);
    const result = normalizeApiError(original);
    expect(result).toBe(original);
  });

  it("wraps a plain Error as unknown", () => {
    const err = normalizeApiError(new Error("something broke"));
    expect(err).toBeInstanceOf(ApiError);
    expect(err.code).toBe("unknown");
    expect(err.message).toBe("something broke");
  });

  it("wraps a non-Error value as unknown", () => {
    const err = normalizeApiError("a string error");
    expect(err).toBeInstanceOf(ApiError);
    expect(err.code).toBe("unknown");
  });

  it("wraps null as unknown", () => {
    const err = normalizeApiError(null);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.code).toBe("unknown");
  });
});

// ---------------------------------------------------------------------------
// isApiError
// ---------------------------------------------------------------------------

describe("isApiError", () => {
  it("returns true for ApiError instances", () => {
    expect(isApiError(new ApiError("e", "not_found", 404))).toBe(true);
  });

  it("returns false for plain Error instances", () => {
    expect(isApiError(new Error("plain"))).toBe(false);
  });

  it("returns false for null", () => {
    expect(isApiError(null)).toBe(false);
  });

  it("returns false for strings", () => {
    expect(isApiError("error string")).toBe(false);
  });
});

// ---------------------------------------------------------------------------
// HTTP status → error code mapping (via normalizeApiError with fake AxiosError)
// ---------------------------------------------------------------------------

describe("HTTP status to error code mapping", () => {
  const cases: Array<[number, ApiErrorCode]> = [
    [400, "bad_request"],
    [401, "unauthorized"],
    [403, "forbidden"],
    [404, "not_found"],
    [409, "conflict"],
    [422, "validation"],
    [500, "server_error"],
    [503, "server_error"],
  ];

  it.each(cases)(
    "status %i maps to code '%s'",
    (status, expectedCode) => {
      // Simulate an AxiosError with a response
      const fakeAxiosError = {
        isAxiosError: true,
        response: {
          status,
          data: { detail: `Error ${status}` },
        },
      };
      const err = normalizeApiError(fakeAxiosError);
      expect(err.code).toBe(expectedCode);
      expect(err.status).toBe(status);
    },
  );
});
