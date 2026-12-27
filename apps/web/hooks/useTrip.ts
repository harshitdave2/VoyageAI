/**
 * useTrip — trip data hooks.
 *
 * Provides TanStack Query hooks for trip CRUD operations.
 * Wraps TripService behind a consistent hook interface so components
 * never import service classes directly.
 *
 * Usage:
 *   const { data: trips, isLoading } = useTripList();
 *   const { data: trip } = useTrip(tripId);
 *   const createTrip = useCreateTrip();
 *   const deleteTrip = useDeleteTrip();
 *   const updateTrip = useUpdateTrip();
 */

"use client";

import { useApiQuery, useApiMutation } from "./useApi";
import { STALE_TIMES } from "@/config";
import type { TripRequest, TripResponse, TripSummary, PaginatedResponse } from "@/lib/types";
import type { TripListParams, CreateTripResponse } from "@/services/trip.service";
import { tripService } from "@/services";

// ---------------------------------------------------------------------------
// Query keys (centralized for cache invalidation)
// ---------------------------------------------------------------------------

export const tripKeys = {
  all:    ["trips"] as const,
  lists:  () => [...tripKeys.all, "list"] as const,
  list:   (params: TripListParams) => [...tripKeys.lists(), params] as const,
  detail: (id: string) => [...tripKeys.all, id] as const,
} as const;

// ---------------------------------------------------------------------------
// useTripList
// ---------------------------------------------------------------------------

/**
 * Fetch a paginated list of the current user's trips.
 * Phase 9D: Replace placeholder with real TripService.listTrips() call.
 */
export function useTripList(params: TripListParams = {}) {
  return useApiQuery<PaginatedResponse<TripSummary>>({
    queryKey: tripKeys.list(params),
    queryFn: () => tripService.listTrips(params),
    staleTime: STALE_TIMES.trips,
  });
}

// ---------------------------------------------------------------------------
// useTrip
// ---------------------------------------------------------------------------

/**
 * Fetch a single trip by ID.
 * Phase 9I: Wired to real TripService.getTrip() — required for itinerary page.
 */
export function useTrip(tripId: string | undefined) {
  return useApiQuery<TripResponse>({
    queryKey: tripKeys.detail(tripId ?? ""),
    queryFn: () => tripService.getTrip(tripId!),
    enabled: Boolean(tripId),
    staleTime: STALE_TIMES.trips,
  });
}

// ---------------------------------------------------------------------------
// useCreateTrip
// ---------------------------------------------------------------------------

/**
 * Mutation hook to create a new trip.
 * The mutation data is CreateTripResponse — use `.trip_id` (not `.id`).
 */
export function useCreateTrip() {
  return useApiMutation<CreateTripResponse, TripRequest>({
    mutationFn: (data) => tripService.createTrip(data),
  });
}

// ---------------------------------------------------------------------------
// useDeleteTrip
// ---------------------------------------------------------------------------

/**
 * Mutation hook to delete a trip by ID.
 * The caller is responsible for navigating away and invalidating caches
 * in the onSuccess callback.
 */
export function useDeleteTrip() {
  return useApiMutation<void, string>({
    mutationFn: (tripId) => tripService.deleteTrip(tripId),
  });
}

// ---------------------------------------------------------------------------
// useUpdateTrip
// ---------------------------------------------------------------------------

/**
 * Mutation hook to partially update a trip.
 * Only PENDING trips can be updated (backend enforces this).
 */
export function useUpdateTrip() {
  return useApiMutation<
    TripResponse,
    { tripId: string; data: Partial<TripRequest> }
  >({
    mutationFn: ({ tripId, data }) => tripService.updateTrip(tripId, data),
  });
}

// ---------------------------------------------------------------------------
// useResetTrip
// ---------------------------------------------------------------------------

/**
 * Mutation hook to reset a FAILED trip back to PENDING.
 *
 * Phase 9M-G2: R2 — FAILED trip recovery.
 *
 * The generate page calls this when POST /generate returns 409 and the
 * trip is in FAILED status. After a successful reset the page can call
 * start() to retry generation without user interaction.
 *
 * Throws ApiError with code "conflict" if the trip is not in FAILED status.
 */
export function useResetTrip() {
  return useApiMutation<
    import("@/services/trip.service").CreateTripResponse,
    string
  >({
    mutationFn: (tripId) => tripService.resetTrip(tripId),
  });
}
