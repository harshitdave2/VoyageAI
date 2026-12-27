/**
 * Recommendation TypeScript types — mirrors schemas/recommendations.py
 */

import type {
  AttractionCategory,
  AvailabilityIndicator,
  BestTimeOfDay,
  DietaryPreference,
  MealType,
} from "./enums";

export interface ScoringMetadata {
  score: number;
  rank: number;
  candidates_considered: number;
  score_components: Record<string, number>;
  strategy_version: string;
}

export interface HotelRecommendation {
  catalogue_id: string;
  name: string;
  address: string;
  rating: number;
  star_rating: number | null;
  price_per_night: string;
  total_cost: string;
  tags: string[];
  images: string[];
  booking_url: string | null;
  highlights: string[];
  availability: AvailabilityIndicator;
  scoring: ScoringMetadata | null;
}

export interface RestaurantRecommendation {
  catalogue_id: string;
  name: string;
  address: string;
  rating: number;
  cuisines: string[];
  dietary_tags: DietaryPreference[];
  meal_type: MealType;
  avg_cost_for_two: string;
  is_vegetarian_only: boolean;
  opening_hours: string | null;
  booking_required: boolean;
  images: string[];
  notes: string | null;
  scoring: ScoringMetadata | null;
}

export interface AttractionRecommendation {
  catalogue_id: string;
  name: string;
  address: string;
  category: AttractionCategory;
  entry_fee: string;
  duration_hours: number;
  best_time: BestTimeOfDay;
  photography_score: number | null;
  photography_allowed: boolean;
  opening_hours: string | null;
  tips: string[];
  images: string[];
  rating: number | null;
  scoring: ScoringMetadata | null;
}

export interface RecommendationContext {
  hotels: HotelRecommendation[];
  restaurants_by_day: RestaurantRecommendation[][];
  attractions_by_day: AttractionRecommendation[][];
  fallback_used: boolean;
  resolution_notes: string[];
}

