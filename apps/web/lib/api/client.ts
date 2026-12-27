/**
 * Axios-based API client.
 *
 * All HTTP communication from the browser to the FastAPI backend goes
 * through this client. Centralising it here means:
 *   - Auth token injection happens in ONE place
 *   - Error transformation is consistent across all features
 *   - Base URL configuration is a single environment variable
 *
 * Token strategy (Phase 9B):
 *   - Access token: injected from tokenStorage (in-memory) as Bearer header.
 *   - Refresh token: httpOnly cookie, sent automatically by the browser.
 *     JavaScript never reads the refresh token value.
 *
 * 401 handling (Phase 9B):
 *   1. Request fails with 401.
 *   2. Attempt one silent refresh via POST /auth/refresh (no body needed —
 *      browser sends httpOnly cookie automatically).
 *   3. On refresh success: retry original request with new access token.
 *   4. On refresh failure: clear access token, emit session_expired event,
 *      reject the original request.
 *
 * Infinite loop prevention:
 *   - _isRefreshing flag ensures only one concurrent refresh attempt.
 *   - Requests that fail while refresh is in progress are queued and
 *     retried together when refresh resolves.
 *   - Retry requests are marked with _retry: true — they bypass the
 *     401 handler if the retry itself gets a 401.
 *
 * Double-serialization prevention (Phase 9M-F2 P1):
 *   - When Axios first sends a request with a JSON body it serializes
 *     `data` to a string via `transformRequest`. On a 401 retry the
 *     original config is reused, so `data` is already a string.
 *   - Re-running `transformRequest` on that string wraps it in quotes
 *     producing invalid JSON that FastAPI/Pydantic rejects with 422.
 *   - Fix: if `originalRequest.data` is already a string, we override
 *     `transformRequest` with an identity function `(d) => d` before
 *     calling `apiClient(originalRequest)`. Non-string bodies (FormData,
 *     Blob, null) are detected by `typeof` and left untouched, preserving
 *     multipart and file-upload compatibility.
 *
 * Usage:
 *   import { apiClient } from "@/lib/api/client";
 *   const response = await apiClient.get<HealthResponse>("/health");
 */

import axios, {
  type AxiosError,
  type AxiosRequestConfig,
  type AxiosResponse,
  type InternalAxiosRequestConfig,
} from "axios";
import { tokenStorage } from "@/lib/auth";
import { authEvents } from "@/lib/auth";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const apiClient = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  headers: {
    "Content-Type": "application/json",
  },
  // 30 seconds — generous for streaming-first responses (Phase 9H).
  timeout: 30_000,
  // Send cookies (httpOnly refresh_token) on all requests.
  withCredentials: true,
});

// ---------------------------------------------------------------------------
// Refresh state — prevents concurrent refresh attempts
// ---------------------------------------------------------------------------

/** True while a refresh call is in flight. */
let _isRefreshing = false;

/**
 * Queue of resolve/reject callbacks for requests that arrived while a
 * refresh was already in progress. Drained when refresh completes.
 */
let _refreshQueue: Array<{
  resolve: (token: string) => void;
  reject: (err: unknown) => void;
}> = [];

function _drainQueue(token: string | null, error: unknown): void {
  _refreshQueue.forEach(({ resolve, reject }) => {
    if (token) {
      resolve(token);
    } else {
      reject(error);
    }
  });
  _refreshQueue = [];
}

// ---------------------------------------------------------------------------
// Augment AxiosRequestConfig to carry retry marker
// ---------------------------------------------------------------------------

interface RetryableRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

// ---------------------------------------------------------------------------
// Request interceptor — inject Authorization header
// ---------------------------------------------------------------------------

apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = tokenStorage.getAccessToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error: AxiosError) => Promise.reject(error),
);

// ---------------------------------------------------------------------------
// Response interceptor — silent refresh on 401
// ---------------------------------------------------------------------------

apiClient.interceptors.response.use(
  // Pass through successful responses unchanged.
  (response: AxiosResponse) => response,

  async (error: AxiosError) => {
    const originalRequest = error.config as RetryableRequestConfig | undefined;

    // Only handle 401 Unauthorized.
    // Only attempt refresh if we have a config to retry.
    // Never retry a request that already was a retry (_retry guard).
    // Never intercept auth endpoints (login, register, refresh) to avoid deadlocks.
    const url = originalRequest?.url || "";
    const isAuthEndpoint =
      url.includes("/auth/login") ||
      url.includes("/auth/register") ||
      url.includes("/auth/refresh");

    if (
      error.response?.status !== 401 ||
      !originalRequest ||
      originalRequest._retry ||
      isAuthEndpoint
    ) {
      return Promise.reject(error);
    }

    // If another refresh is already in flight, queue this request.
    if (_isRefreshing) {
      return new Promise<AxiosResponse>((resolve, reject) => {
        _refreshQueue.push({
          resolve: (newToken: string) => {
            // P1: prevent double-serialization on queued request retry.
            // `originalRequest.data` was serialized to a string by Axios on the
            // first attempt. Skip transformRequest to avoid a second serialize.
            if (typeof originalRequest.data === "string") {
              originalRequest.transformRequest = [(d: unknown) => d];
            }
            originalRequest._retry = true;
            originalRequest.headers.Authorization = `Bearer ${newToken}`;
            resolve(apiClient(originalRequest));
          },
          reject,
        });
      });
    }

    // Mark refresh in progress and this request as already-retried.
    _isRefreshing = true;
    originalRequest._retry = true;

    try {
      // POST /auth/refresh with empty body.
      // Browser sends the httpOnly cookie automatically (withCredentials: true).
      // We import authService lazily to avoid circular module dependencies.
      const { authService } = await import("@/services/auth.service");
      const tokenData = await authService.refresh();
      const newAccessToken = tokenData.access_token;

      // Drain the queue: all waiting requests get the new token.
      _drainQueue(newAccessToken, null);

      // P1: prevent double-serialization on retry.
      // Axios already serialized `data` to a JSON string before the first
      // attempt failed with 401. Re-running transformRequest on a string
      // produces `"\"...\""`— an extra level of JSON encoding that FastAPI's
      // Pydantic parser rejects with 422.
      // Non-string bodies (FormData, Blob, null, undefined) are untouched,
      // preserving multipart/form-data and file-upload compatibility.
      if (typeof originalRequest.data === "string") {
        originalRequest.transformRequest = [(d: unknown) => d];
      }

      // Retry the original request with the new token.
      originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;
      return apiClient(originalRequest);
    } catch (refreshError) {
      // Refresh failed — session is gone.
      tokenStorage.clearAccessToken();
      _drainQueue(null, refreshError);

      // Notify the application so SSE connections etc. can be torn down.
      authEvents.emit({ type: "session_expired", reason: "refresh_failed" });

      return Promise.reject(refreshError);
    } finally {
      _isRefreshing = false;
    }
  },
);
