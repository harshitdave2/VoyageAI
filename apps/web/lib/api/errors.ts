/**
 * API error normalization.
 *
 * Converts raw AxiosErrors into strongly-typed ApiError instances.
 * Every feature in the application catches `ApiError`, never `AxiosError`.
 *
 * Design contract:
 *   - `code`     — machine-readable error category (for switch statements in UI)
 *   - `status`   — HTTP status code, or 0 for network errors
 *   - `message`  — human-readable message (safe to display)
 *   - `detail`   — raw backend ErrorResponse.detail (for form field errors)
 *
 * Usage:
 *   try {
 *     await apiGet<TripResponse>("/trips/123");
 *   } catch (err) {
 *     if (isApiError(err)) {
 *       switch (err.code) {
 *         case "unauthorized": // redirect to login
 *         case "not_found":    // show 404 state
 *         case "validation":   // show field errors via err.detail
 *       }
 *     }
 *   }
 */

import type { AxiosError } from "axios";
import type { ErrorDetail, ErrorResponse } from "@/lib/types";

// ---------------------------------------------------------------------------
// Error code enum
// ---------------------------------------------------------------------------

export type ApiErrorCode =
  | "bad_request"        // 400
  | "unauthorized"       // 401 — not authenticated
  | "forbidden"          // 403 — authenticated but not allowed
  | "not_found"          // 404
  | "conflict"           // 409 — e.g. duplicate trip generation
  | "validation"         // 422 — field-level validation errors
  | "server_error"       // 500+
  | "network_error"      // No response (offline, CORS, etc.)
  | "timeout"            // Request timed out
  | "unknown";           // Anything else

// ---------------------------------------------------------------------------
// ApiError class
// ---------------------------------------------------------------------------

export class ApiError extends Error {
  /** Machine-readable error category. */
  readonly code: ApiErrorCode;

  /** HTTP status code. 0 means no response was received. */
  readonly status: number;

  /**
   * Raw backend ErrorResponse.detail — present for 400/422 responses.
   * May be a string (single error) or an array (field-level validation errors).
   */
  readonly detail: string | ErrorDetail[] | null;

  /** Backend request_id for correlation with server logs. */
  readonly requestId: string | null;

  constructor(
    message: string,
    code: ApiErrorCode,
    status: number,
    detail: string | ErrorDetail[] | null = null,
    requestId: string | null = null,
  ) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.detail = detail;
    this.requestId = requestId;
  }

  /**
   * Returns field-level validation errors as a flat `field → message` map.
   * Only useful when `code === "validation"`.
   */
  getFieldErrors(): Record<string, string> {
    if (!Array.isArray(this.detail)) return {};
    const result: Record<string, string> = {};
    for (const err of this.detail) {
      // FastAPI loc format: ["body", "field_name"] or ["query", "field_name"]
      const field = err.loc.slice(1).join(".");
      if (field) result[field] = err.msg;
    }
    return result;
  }

  /** True if this is a field-validation error with structured detail. */
  get hasFieldErrors(): boolean {
    return Array.isArray(this.detail) && this.detail.length > 0;
  }
}

// ---------------------------------------------------------------------------
// Status → code mapping
// ---------------------------------------------------------------------------

function codeFromStatus(status: number): ApiErrorCode {
  switch (status) {
    case 400: return "bad_request";
    case 401: return "unauthorized";
    case 403: return "forbidden";
    case 404: return "not_found";
    case 409: return "conflict";
    case 422: return "validation";
    default:
      if (status >= 500) return "server_error";
      return "unknown";
  }
}

// ---------------------------------------------------------------------------
// Normalization function
// ---------------------------------------------------------------------------

/**
 * Convert any thrown value into an `ApiError`.
 *
 * Should be called in every catch block that touches the API layer.
 * If the value is already an `ApiError`, it is returned unchanged.
 */
export function normalizeApiError(err: unknown): ApiError {
  // Already normalized — pass through.
  if (isApiError(err)) return err;

  // Axios error with a response (HTTP error).
  if (isAxiosError(err) && err.response) {
    const { status, data } = err.response;
    const body = data as Partial<ErrorResponse>;
    const message =
      typeof body.detail === "string"
        ? body.detail
        : `Request failed with status ${status}`;

    return new ApiError(
      message,
      codeFromStatus(status),
      status,
      body.detail ?? null,
      body.request_id ?? null,
    );
  }

  // Axios error without a response (network/timeout).
  if (isAxiosError(err)) {
    if (err.code === "ECONNABORTED" || err.code === "ETIMEDOUT") {
      return new ApiError(
        "The request timed out. Please check your connection and try again.",
        "timeout",
        0,
      );
    }
    return new ApiError(
      "Unable to reach the server. Please check your connection.",
      "network_error",
      0,
    );
  }

  // Unknown — wrap it.
  const message =
    err instanceof Error ? err.message : "An unexpected error occurred.";
  return new ApiError(message, "unknown", 0);
}

// ---------------------------------------------------------------------------
// Type guards
// ---------------------------------------------------------------------------

/** Type guard: true if `value` is an `ApiError`. */
export function isApiError(value: unknown): value is ApiError {
  return value instanceof ApiError;
}

/** Type guard: true if `value` looks like an AxiosError. */
function isAxiosError(value: unknown): value is AxiosError {
  return (
    typeof value === "object" &&
    value !== null &&
    "isAxiosError" in value &&
    (value as Record<string, unknown>).isAxiosError === true
  );
}
