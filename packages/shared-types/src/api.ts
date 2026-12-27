/**
 * API HTTP contract types — mirrors schemas/api/*.py
 *
 * All types needed for interacting with the FastAPI backend via HTTP.
 */

import type { TripResponse, TripSummary } from "./trip";
import type { ItineraryResponse, ItinerarySummary } from "./itinerary";

// ---------------------------------------------------------------------------
// Generic envelope
// ---------------------------------------------------------------------------

export interface PaginationMeta {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  meta: PaginationMeta;
}

export interface ErrorDetail {
  loc: (string | number)[];
  msg: string;
  type: string;
}

export interface ErrorResponse {
  detail: string | ErrorDetail[];
  code: string | null;
  request_id: string | null;
}

// ---------------------------------------------------------------------------
// Health
// ---------------------------------------------------------------------------

export type ServiceStatus = "ok" | "unreachable" | "degraded";

export interface HealthResponse {
  status: "ok" | "degraded";
  version: string;
  environment: string;
  services: {
    database: ServiceStatus;
    cache: ServiceStatus;
  };
}

// ---------------------------------------------------------------------------
// Auth
// ---------------------------------------------------------------------------

export interface RegisterRequest {
  email: string;
  password: string;
  full_name: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
}

export interface RefreshRequest {
  refresh_token?: string;
}

// ---------------------------------------------------------------------------
// Trips
// ---------------------------------------------------------------------------

export interface CreateTripResponse {
  trip_id: string;
  status: "pending";
  stream_url: string;
}

export type TripListResponse = PaginatedResponse<TripSummary>;
export type TripDetailResponse = TripResponse;

export interface UpdateTripRequest {
  preferences?: import("./preferences").TravelerPreferences;
}

export interface ShareTripResponse {
  share_url: string;
  share_token: string;
  is_public: boolean;
}

// ---------------------------------------------------------------------------
// Itinerary
// ---------------------------------------------------------------------------

export interface GenerateItineraryRequest {
  trip_id: string;
  force_regenerate?: boolean;
}

export interface GenerateItineraryResponse {
  trip_id: string;
  itinerary_id: string | null;
  status: "generating" | "completed";
  stream_url: string;
}

export type ItineraryDetailResponse = ItineraryResponse;

export interface ItineraryVersionListResponse {
  trip_id: string;
  versions: ItinerarySummary[];
}
