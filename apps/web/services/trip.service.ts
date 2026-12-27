/**
 * TripService — interface definition.
 *
 * Defines the contract for all trip CRUD operations.
 * Implementation is provided in Phase 9D.
 *
 * All methods throw `ApiError` (from @/lib/api/errors) on failure.
 * Callers should catch `ApiError` and handle `err.code` appropriately.
 *
 * Phase 9D: Implement using apiGet/apiPost/apiPatch/apiDelete from @/lib/api.
 */

import type {
  PaginatedResponse,
  TripRequest,
  TripResponse,
  TripSummary,
} from "@/lib/types";

// ---------------------------------------------------------------------------
// Create-trip response — matches backend CreateTripResponse schema
// ---------------------------------------------------------------------------

/**
 * Backend POST /api/v1/trips → CreateTripResponse.
 *
 * NOTE: The field is `trip_id` (UUID as string), NOT `id`.
 * This differs from TripSummary/TripResponse which use `id`.
 * Source: schemas/api/trips.py :: CreateTripResponse
 */
export interface CreateTripResponse {
  trip_id: string;
  status: string;
  message: string;
}

// ---------------------------------------------------------------------------
// Pagination parameters
// ---------------------------------------------------------------------------

export interface TripListParams {
  page?: number;
  page_size?: number;
}

// ---------------------------------------------------------------------------
// TripService interface
// ---------------------------------------------------------------------------

export interface TripService {
  /**
   * List the current user's trips with pagination.
   * Phase 9D: GET /api/v1/trips
   */
  listTrips(params?: TripListParams): Promise<PaginatedResponse<TripSummary>>;

  /**
   * Fetch a single trip by ID.
   * Throws ApiError with code "not_found" if the trip doesn't exist.
   * Throws ApiError with code "forbidden" if the trip belongs to another user.
   * Phase 9D: GET /api/v1/trips/{trip_id}
   */
  getTrip(tripId: string): Promise<TripResponse>;

  /**
   * Create a new trip.
   * Returns CreateTripResponse — note the field is `trip_id`, not `id`.
   * Phase 9D: POST /api/v1/trips → CreateTripResponse
   */
  createTrip(data: TripRequest): Promise<CreateTripResponse>;

  /**
   * Update an existing trip's preferences.
   * Only PENDING trips can be updated.
   * Phase 9D: PATCH /api/v1/trips/{trip_id}
   */
  updateTrip(tripId: string, data: Partial<TripRequest>): Promise<TripResponse>;

  /**
   * Delete a trip.
   * Phase 9D: DELETE /api/v1/trips/{trip_id}
   */
  deleteTrip(tripId: string): Promise<void>;

  /**
   * Reset a FAILED trip back to PENDING so generation can be retried.
   * Throws ApiError with code "conflict" if the trip is not in FAILED status.
   * Phase 9M-G2: PATCH /api/v1/trips/{trip_id}/reset
   */
  resetTrip(tripId: string): Promise<CreateTripResponse>;
}

// ---------------------------------------------------------------------------
// Implementation
// ---------------------------------------------------------------------------

import { apiGet, apiPost, apiPatch, apiDelete } from "@/lib/api";

export const tripService: TripService = {
  async listTrips(params) {
    return apiGet("/trips", { params });
  },
  async getTrip(tripId) {
    return apiGet(`/trips/${tripId}`);
  },
  async createTrip(data): Promise<CreateTripResponse> {
    return apiPost<CreateTripResponse>("/trips", data);
  },
  async updateTrip(tripId, data) {
    return apiPatch(`/trips/${tripId}`, data);
  },
  async deleteTrip(tripId) {
    return apiDelete(`/trips/${tripId}`);
  },
  async resetTrip(tripId): Promise<CreateTripResponse> {
    return apiPatch<CreateTripResponse>(`/trips/${tripId}/reset`, {});
  },
};
