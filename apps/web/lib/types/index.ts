/**
 * Frontend type definitions.
 *
 * Re-exports everything from @travel-planner/shared-types.
 * This is the only file in apps/web that imports from the shared package —
 * all other frontend modules import from here (@/lib/types).
 *
 * This indirection gives us one place to:
 *   1. Add web-specific type augmentations
 *   2. Override shared types for frontend-only concerns
 *   3. Keep import paths stable if the shared package is renamed
 */

export * from "@travel-planner/shared-types";

// ---------------------------------------------------------------------------
// Generic API response wrappers
// ---------------------------------------------------------------------------

/**
 * Standard envelope for a single-resource API response.
 * Used when the backend returns `{ data: T }`.
 */
export interface ApiResponse<T> {
  data: T;
}

/**
 * Pagination metadata returned alongside list responses.
 * Matches the backend `PaginatedResponse` schema.
 */
export interface Pagination {
  /** Total number of items matching the query (across all pages). */
  total: number;
  /** Current page number (1-indexed). */
  page: number;
  /** Maximum items per page. */
  page_size: number;
  /** True when a next page is available. */
  has_next: boolean;
  /** True when a previous page is available. */
  has_prev: boolean;
}

// ---------------------------------------------------------------------------
// Routing types
// ---------------------------------------------------------------------------

/**
 * Metadata associated with a frontend route.
 *
 * Used by:
 *   - Layout components (page title, breadcrumbs)
 *   - Middleware (auth guard — Phase 9B)
 *   - Navigation components (active state, descriptions)
 */
export interface RouteMeta {
  /** Display title for this route (used in <title> and breadcrumbs). */
  title: string;
  /** SEO meta description. */
  description: string;
  /** Whether this route requires an authenticated session. */
  requiresAuth: boolean;
  /** Whether this route is visible to unauthenticated users. */
  isPublic: boolean;
}

// ---------------------------------------------------------------------------
// Web-only type augmentations
// ---------------------------------------------------------------------------

/** UI state for the trip planning wizard. Not stored in the backend. */
export type WizardStep =
  | "route"
  | "dates"
  | "budget"
  | "travelers"
  | "preferences"
  | "review";

/** Async operation state for React Query-driven UI. */
export type AsyncStatus = "idle" | "loading" | "success" | "error";

/** Form field error shape for react-hook-form integration (Phase 9E). */
export interface FieldError {
  field: string;
  message: string;
}

// ---------------------------------------------------------------------------
// Service layer utility types
// ---------------------------------------------------------------------------

/**
 * Type for a deferred / lazy value — useful for service stubs.
 * Phase 9B+: Replace `NotImplemented` stubs with real implementations.
 */
export type NotImplemented = never;

/**
 * Query key factory return type for TanStack Query keys.
 * All query keys are arrays so they can be efficiently invalidated.
 */
export type QueryKey = readonly (string | number | null | undefined | object)[];

// ---------------------------------------------------------------------------
// Auth types — exact mirrors of backend Pydantic schemas
// Source: apps/api/schemas/api/auth.py
// ---------------------------------------------------------------------------

/**
 * POST /api/v1/auth/login — request body.
 * Source: LoginRequest (schemas/api/auth.py)
 */
export interface LoginRequest {
  email: string;
  password: string;
}

/**
 * POST /api/v1/auth/register — request body.
 * Source: RegisterRequest (schemas/api/auth.py)
 *
 * Password rules enforced server-side:
 *   - 8–128 characters
 *   - Must contain: ≥1 uppercase, ≥1 lowercase, ≥1 digit
 */
export interface RegisterRequest {
  email: string;
  password: string;
  full_name: string;
}

/**
 * POST /auth/login or /auth/refresh — success response.
 * Source: TokenResponse (schemas/api/auth.py)
 */
export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
  /** Access token lifetime in seconds (default: 1800 = 30 min). */
  expires_in: number;
}

/**
 * POST /api/v1/auth/register — success response.
 * Source: RegisterResponse (schemas/api/auth.py)
 *
 * Backend returns tokens immediately — client is authenticated after
 * registration. No second login call required.
 */
export interface RegisterResponse {
  user: UserResponse;
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
  expires_in: number;
}

/**
 * GET /api/v1/auth/me — response body.
 * Also embedded in RegisterResponse.
 * Source: UserResponse (schemas/api/auth.py)
 *
 * Safe read-side user shape — never includes hashed_password.
 */
export interface UserResponse {
  /** UUID as string */
  id: string;
  email: string;
  full_name: string | null;
  avatar_url: string | null;
  /** "user" | "premium" | "admin" */
  role: string;
  is_verified: boolean;
  /** ISO 8601 datetime string */
  created_at: string;
}

