/**
 * useItinerary — itinerary data hook.
 *
 * Phase 9I: TanStack Query hook for fetching a complete itinerary by ID.
 *
 * Itineraries are immutable once generated — stale time is set to 5 min
 * and we only retry once on network failure.
 *
 * Usage:
 *   const { data: itinerary, isLoading, error } = useItinerary(itineraryId);
 */

"use client";

import { useApiQuery } from "./useApi";
import { itineraryService } from "@/services";
import type { ItineraryDetailResponse } from "@/lib/types";

// ---------------------------------------------------------------------------
// Query keys (centralized for cache invalidation)
// ---------------------------------------------------------------------------

export const itineraryKeys = {
  all:    ["itineraries"] as const,
  detail: (id: string) => [...itineraryKeys.all, id] as const,
} as const;

// ---------------------------------------------------------------------------
// useItinerary
// ---------------------------------------------------------------------------

/**
 * Fetch the full itinerary detail for a given itinerary ID.
 * Wraps GET /api/v1/itinerary/{itineraryId}.
 *
 * Returns undefined while loading or when itineraryId is not provided.
 * Surfaces ApiError on failure — components should handle .code for 404/403.
 */
export function useItinerary(itineraryId: string | undefined) {
  return useApiQuery<ItineraryDetailResponse>({
    queryKey: itineraryKeys.detail(itineraryId ?? ""),
    queryFn:  () => itineraryService.getItinerary(itineraryId!),
    enabled:  Boolean(itineraryId),
    // Itineraries do not change once generated — 5 min stale time is generous.
    staleTime: 5 * 60 * 1_000,
    // Retry once on network error before surfacing the error state.
    retry: 1,
  });
}
