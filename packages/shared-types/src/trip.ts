/**
 * Trip TypeScript types — mirrors schemas/trip.py
 */

import type { TripStatus } from "./enums";
import type { TravelerPreferences } from "./preferences";

export interface TravelOption {
  name: string;
  mode: string;
  departure: string;
  duration: number;
}
export interface JourneyLeg {
  origin: string;
  city: string;
  start: number;
  days: number;
  date: string;
  km: number | null;
  options: TravelOption[];
  estimates: Record<string, number>;
  notices: string[];
  hotels: string[];
  area: string;
  sights: string[];
  food: string[];
  tip: string;
  room: string;
  room_target: number;
  arrival: number | null;
  service: string | null;
}

export interface TripRequest {
  preferred_departure?: string;
  stop_days?: number[];
  origin_city: string;
  destination_city: string;
  additional_destinations?: string[];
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
  additional_destinations?: string[];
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
  preferred_departure?: string;
  stop_days?: number[];
  legs?: JourneyLeg[];
  itinerary_id?: string | null;
  return_date: string | null;
  preferences: TravelerPreferences;
  is_public: boolean;
  updated_at: string;
}
