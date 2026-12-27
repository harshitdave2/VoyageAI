/**
 * API error normalization tests.
 *
 * Verifies that normalizeApiError correctly classifies all error types
 * and that ApiError surfaces the right codes and field errors.
 */

import { describe, it, expect } from "vitest";
import { ApiError, normalizeApiError, isApiError } from "@/lib/api/errors";

// ---------------------------------------------------------------------------
// Helpers to build mock AxiosErrors
// ---------------------------------------------------------------------------

function makeAxiosError(
  status: number,
  detail: string | object,
  code?: string,
) {
  return {
    isAxiosError: true,
    response: {
      status,
      data: {
        detail,
        code: null,
        request_id: "req-test-123",
      },
    },
    code,
    message: `Request failed with status ${status}`,
  };
}

function makeNetworkError() {
  return {
    isAxiosError: true,
    response: undefined,
    code: "ERR_NETWORK",
    message: "Network Error",
  };
}

function makeTimeoutError() {
  return {
    isAxiosError: true,
    response: undefined,
    code: "ECONNABORTED",
    message: "timeout of 30000ms exceeded",
  };
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

describe("normalizeApiError", () => {
  it("normalizes a 401 response to code='unauthorized'", () => {
    const err = normalizeApiError(makeAxiosError(401, "Not authenticated"));
    expect(err).toBeInstanceOf(ApiError);
    expect(err.code).toBe("unauthorized");
    expect(err.status).toBe(401);
  });

  it("normalizes a 403 response to code='forbidden'", () => {
    const err = normalizeApiError(makeAxiosError(403, "Access denied"));
    expect(err.code).toBe("forbidden");
    expect(err.status).toBe(403);
  });

  it("normalizes a 404 response to code='not_found'", () => {
    const err = normalizeApiError(makeAxiosError(404, "Trip not found"));
    expect(err.code).toBe("not_found");
  });

  it("normalizes a 409 response to code='conflict'", () => {
    const err = normalizeApiError(makeAxiosError(409, "Trip already generating"));
    expect(err.code).toBe("conflict");
  });

  it("normalizes a 422 response to code='validation'", () => {
    const detail = [
      { loc: ["body", "email"], msg: "value is not a valid email address", type: "value_error" },
    ];
    const err = normalizeApiError(makeAxiosError(422, detail));
    expect(err.code).toBe("validation");
    expect(err.hasFieldErrors).toBe(true);
  });

  it("normalizes a 500 response to code='server_error'", () => {
    const err = normalizeApiError(makeAxiosError(500, "Internal Server Error"));
    expect(err.code).toBe("server_error");
  });

  it("normalizes a network error to code='network_error'", () => {
    const err = normalizeApiError(makeNetworkError());
    expect(err.code).toBe("network_error");
    expect(err.status).toBe(0);
  });

  it("normalizes a timeout error to code='timeout'", () => {
    const err = normalizeApiError(makeTimeoutError());
    expect(err.code).toBe("timeout");
  });

  it("passes through an already-normalized ApiError unchanged", () => {
    const original = new ApiError("msg", "not_found", 404);
    const result = normalizeApiError(original);
    expect(result).toBe(original);
  });

  it("normalizes a plain Error to code='unknown'", () => {
    const err = normalizeApiError(new Error("something broke"));
    expect(err.code).toBe("unknown");
    expect(err.message).toBe("something broke");
  });

  it("normalizes null/non-error to code='unknown'", () => {
    const err = normalizeApiError(null);
    expect(err.code).toBe("unknown");
  });
});

describe("ApiError.getFieldErrors", () => {
  it("returns a field→message map for validation errors", () => {
    const detail = [
      { loc: ["body", "email"], msg: "invalid email", type: "value_error" },
      { loc: ["body", "password"], msg: "too short", type: "value_error" },
    ];
    const err = new ApiError("Validation failed", "validation", 422, detail);
    const fieldErrors = err.getFieldErrors();
    expect(fieldErrors["email"]).toBe("invalid email");
    expect(fieldErrors["password"]).toBe("too short");
  });

  it("returns empty object when detail is a string", () => {
    const err = new ApiError("Not found", "not_found", 404, "Trip not found");
    expect(err.getFieldErrors()).toEqual({});
  });

  it("returns empty object when detail is null", () => {
    const err = new ApiError("Error", "server_error", 500, null);
    expect(err.getFieldErrors()).toEqual({});
  });
});

describe("isApiError", () => {
  it("returns true for ApiError instances", () => {
    expect(isApiError(new ApiError("msg", "unknown", 0))).toBe(true);
  });

  it("returns false for plain Error", () => {
    expect(isApiError(new Error("msg"))).toBe(false);
  });

  it("returns false for null", () => {
    expect(isApiError(null)).toBe(false);
  });

  it("returns false for strings", () => {
    expect(isApiError("error string")).toBe(false);
  });
});
