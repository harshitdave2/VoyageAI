/**
 * TanStack Query default configuration.
 *
 * Defines the canonical QueryClient options used across the application.
 * Extracted from components/providers/index.tsx so these values can be
 * imported by tests and service-layer code without importing React.
 *
 * All query-specific overrides belong in the individual useQuery() call,
 * not here.
 */

import type { QueryClientConfig } from "@tanstack/react-query";

// ---------------------------------------------------------------------------
// Timing constants (milliseconds)
// ---------------------------------------------------------------------------

/** Data is fresh for 60 seconds before a background refetch is triggered. */
export const DEFAULT_STALE_TIME = 60 * 1_000;

/** Time before inactive queries are garbage-collected (5 minutes). */
export const DEFAULT_GC_TIME = 5 * 60 * 1_000;

/** Retry once on transient failure before showing an error state. */
export const DEFAULT_QUERY_RETRY = 1;

/** Never retry mutations — the user should re-submit explicitly. */
export const DEFAULT_MUTATION_RETRY = 0;

// ---------------------------------------------------------------------------
// Named stale times for common data categories
// ---------------------------------------------------------------------------

export const STALE_TIMES = {
  /** User profile and auth state — refresh aggressively. */
  user: 30 * 1_000,
  /** Trip list — moderately fresh. */
  trips: 60 * 1_000,
  /** Static reference data (cities, transport modes) — long-lived. */
  reference: 10 * 60 * 1_000,
  /** Never stale — use for immutable data. */
  forever: Infinity,
} as const;

// ---------------------------------------------------------------------------
// QueryClient config factory
// ---------------------------------------------------------------------------

/** Returns the default QueryClient configuration object. */
export function buildQueryClientConfig(): QueryClientConfig {
  return {
    defaultOptions: {
      queries: {
        staleTime: DEFAULT_STALE_TIME,
        gcTime: DEFAULT_GC_TIME,
        retry: DEFAULT_QUERY_RETRY,
        refetchOnWindowFocus: false,
      },
      mutations: {
        retry: DEFAULT_MUTATION_RETRY,
      },
    },
  };
}
