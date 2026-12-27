/**
 * Trip TypeScript types — mirrors schemas/trip.py
 */

import type { TripStatus } from "./enums";
import type { TravelerPreferences } from "./preferences";

export interface TripRequest {
  origin_city: string;
  destination_city: string;
  departure_date: string;        // ISO date "YYYY-MM-DD"
  return_date: string | null;
  num_days: number;
  total_budget: string;          // Decimal as string to avoid float loss
  currency: string;
  num_travelers: number;
  preferences: TravelerPreferences;
}

export interface TripSummary {
  id: string;
  origin_city: string;
  destination_city: string;
  departure_date: string;
  num_days: number;
  total_budget: string;
  currency: string;
  num_travelers: number;
  status: TripStatus;
  share_token: string | null;
  created_at: string;
}

export interface TripResponse extends TripSummary {
  itinerary_id?: string | null;
  return_date: string | null;
  preferences: TravelerPreferences;
  is_public: boolean;
  updated_at: string;
}
