/**
 * Itinerary TypeScript types — mirrors schemas/itinerary.py
 */

import type { ReplanTrigger } from "./enums";
import type { BudgetAllocation } from "./budget";
import type {
  AttractionRecommendation,
  HotelRecommendation,
  RestaurantRecommendation,
} from "./recommendations";
import type { TransportDecision } from "./transport";

export interface DayActivity {
  sequence: number;
  time: string | null;          // "HH:MM"
  activity_type: string;
  title: string;
  description: string;
  duration_minutes: number | null;
  cost: string;
  location: string | null;
  notes: string | null;
}

export interface DayPlan {
  day: number;
  date: string;                 // ISO date "YYYY-MM-DD"
  title: string;
  theme: string;
  transport: TransportDecision | null;
  hotel: HotelRecommendation | null;
  meals: RestaurantRecommendation[];
  attractions: AttractionRecommendation[];
  activities: DayActivity[];
  ai_notes: string;
  estimated_daily_cost: string;
}

export interface GenerationMetadata {
  model: string;
  prompt_version: string;
  total_tokens: number;
  prompt_tokens: number;
  completion_tokens: number;
  latency_ms: number;
  llm_calls: number;
  cost_usd: number | null;
}

export interface ItineraryResponse {
  itinerary_id: string;
  trip_id: string;
  day_plans: DayPlan[];
  outbound_transport: TransportDecision | null;
  return_transport: TransportDecision | null;
  budget_allocation: BudgetAllocation;
  ai_explanation: string;
  total_cost_estimate: string;
  transport_cost: string;
  accommodation_cost: string;
  food_cost: string;
  activities_cost: string;
  generation_meta: GenerationMetadata | null;
  recommendation_context: unknown | null;  // Detailed type in Phase 4
  version: number;
  parent_itinerary_id: string | null;
  replan_trigger: ReplanTrigger | null;
  changed_constraints: Record<string, unknown> | null;
  created_at: string;
}

export interface ItinerarySummary {
  itinerary_id: string;
  version: number;
  total_cost_estimate: string;
  transport_cost: string;
  accommodation_cost: string;
  created_at: string;
}
