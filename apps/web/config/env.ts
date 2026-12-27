/**
 * Environment configuration.
 *
 * All environment variables consumed by the web app are declared here.
 * No other file reads `process.env` directly — use this module.
 *
 * NEXT_PUBLIC_* variables are inlined at build time by Next.js.
 * Server-only variables (no NEXT_PUBLIC_ prefix) must only be read in
 * Server Components or Route Handlers.
 */

// ---------------------------------------------------------------------------
// API
// ---------------------------------------------------------------------------

/** Base URL of the FastAPI backend. Defaults to local dev server. */
export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** Base URL of the web application itself. */
export const APP_URL =
  process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";

// ---------------------------------------------------------------------------
// Auth
// ---------------------------------------------------------------------------

/**
 * The name of the httpOnly refresh token cookie set by the backend.
 * Must match `_REFRESH_COOKIE` in apps/api/api/v1/auth.py.
 *
 * Used by:
 *   - middleware.ts  — cookie presence gate (Layer 1)
 *   - auth.service.ts — documentation only (JS never reads the cookie value)
 */
export const SESSION_COOKIE_NAME = "refresh_token";

/**
 * Secret used for server-side operations (e.g., future JWT verification in
 * Next.js Route Handlers or middleware signing).
 *
 * SERVER-ONLY — never use in client components.
 * Must be set via .env.local or deployment secrets in production.
 */
export const AUTH_SECRET = process.env.AUTH_SECRET ?? "";

// ---------------------------------------------------------------------------
// Feature flags
// ---------------------------------------------------------------------------

/**
 * Feature flag object.
 *
 * Phase 9C+: Replace boolean values with remote flag evaluation
 * (e.g., LaunchDarkly, Statsig) injected at the edge.
 */
export const FEATURES = {
  /** Phase 9H: Enable SSE-based itinerary streaming viewer. */
  streamingGeneration: false,
  /** Phase 9C: Enable trip wizard multi-step form. */
  tripWizard: false,
  /** Phase 9D: Enable dashboard trip list. */
  dashboard: false,
} as const;

export type FeatureFlag = keyof typeof FEATURES;

// ---------------------------------------------------------------------------
// Runtime environment
// ---------------------------------------------------------------------------

export const IS_PRODUCTION = process.env.NODE_ENV === "production";
export const IS_DEVELOPMENT = process.env.NODE_ENV === "development";
export const IS_TEST = process.env.NODE_ENV === "test";
