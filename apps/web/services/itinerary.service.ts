/**
 * ItineraryService — Phase 9I
 *
 * REST client for itinerary retrieval.
 * The generation flow is handled separately by generation.service.ts.
 *
 * Endpoint:
 *   GET /api/v1/itinerary/{itineraryId} → ItineraryDetailResponse
 *
 * All methods throw `ApiError` on failure.
 */

import { apiGet } from "@/lib/api";
import type { ItineraryDetailResponse, ItineraryVersionListResponse } from "@/lib/types";

export const itineraryService = {
  /**
   * Fetch the full itinerary detail for a given itinerary ID.
   * GET /api/v1/itinerary/{itineraryId}
   */
  async getItinerary(itineraryId: string): Promise<ItineraryDetailResponse> {
    return apiGet(`/itinerary/${itineraryId}`);
  },

  /**
   * Fetch all itinerary versions for a trip.
   * GET /api/v1/trips/{tripId}/itinerary/versions
   */
  async getVersions(tripId: string): Promise<ItineraryVersionListResponse> {
    return apiGet(`/trips/${tripId}/itinerary/versions`);
  },
} as const;
