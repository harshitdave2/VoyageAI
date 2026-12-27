/**
 * Request helpers.
 *
 * Thin typed wrappers over `apiClient` that:
 *   1. Extract `response.data` so callers work with `T` directly
 *   2. Normalize all errors through `normalizeApiError`
 *   3. Accept `AxiosRequestConfig` overrides for per-request settings
 *
 * No feature module should call `apiClient.get()` directly — import from here.
 *
 * Usage:
 *   import { apiGet, apiPost } from "@/lib/api";
 *
 *   const trips = await apiGet<TripListResponse>("/trips");
 *   const trip  = await apiPost<TripResponse>("/trips", payload);
 */

import type { AxiosRequestConfig } from "axios";
import { apiClient } from "./client";
import { normalizeApiError } from "./errors";

// ---------------------------------------------------------------------------
// Generic request wrapper
// ---------------------------------------------------------------------------

async function request<T>(
  method: "get" | "post" | "patch" | "put" | "delete",
  url: string,
  data?: unknown,
  config?: AxiosRequestConfig,
): Promise<T> {
  try {
    const response = await apiClient.request<T>({
      method,
      url,
      data,
      ...config,
    });
    return response.data;
  } catch (err) {
    throw normalizeApiError(err);
  }
}

// ---------------------------------------------------------------------------
// HTTP verb helpers
// ---------------------------------------------------------------------------

/** Perform a GET request and return the typed response body. */
export function apiGet<T>(
  url: string,
  config?: AxiosRequestConfig,
): Promise<T> {
  return request<T>("get", url, undefined, config);
}

/** Perform a POST request and return the typed response body. */
export function apiPost<T>(
  url: string,
  data?: unknown,
  config?: AxiosRequestConfig,
): Promise<T> {
  return request<T>("post", url, data, config);
}

/** Perform a PATCH request and return the typed response body. */
export function apiPatch<T>(
  url: string,
  data?: unknown,
  config?: AxiosRequestConfig,
): Promise<T> {
  return request<T>("patch", url, data, config);
}

/** Perform a PUT request and return the typed response body. */
export function apiPut<T>(
  url: string,
  data?: unknown,
  config?: AxiosRequestConfig,
): Promise<T> {
  return request<T>("put", url, data, config);
}

/**
 * Perform a DELETE request.
 * Returns `void` — DELETE responses typically have no body.
 */
export async function apiDelete(
  url: string,
  config?: AxiosRequestConfig,
): Promise<void> {
  return request<void>("delete", url, undefined, config);
}
