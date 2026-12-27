/**
 * lib/api/index.ts — API layer barrel export.
 *
 * Import everything API-related from here:
 *   import { apiGet, apiPost, ApiError, isApiError } from "@/lib/api";
 *
 * Do NOT import from sub-modules directly outside of lib/api/.
 */

// HTTP client (exposed for edge cases like custom configs)
export { apiClient } from "./client";

// Request helpers — use these instead of apiClient directly
export { apiGet, apiPost, apiPatch, apiPut, apiDelete } from "./request";

// Error model
export {
  ApiError,
  normalizeApiError,
  isApiError,
} from "./errors";
export type { ApiErrorCode } from "./errors";
