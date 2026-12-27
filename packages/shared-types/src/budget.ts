/**
 * Budget TypeScript types — mirrors schemas/budget.py
 */

import type { BudgetBucket } from "./enums";

export interface DailyBudget {
  day: number;
  transport: string;
  hotel: string;
  food: string;
  activities: string;
  misc: string;
  total: string;
}

export interface BudgetAllocation {
  total_budget: string;
  currency: string;
  transport_budget: string;
  hotel_per_night: string;
  food_per_day: string;
  activities_per_day: string;
  misc_per_day: string;
  buffer_amount: string;
  price_bucket: BudgetBucket;
  daily_breakdown: DailyBudget[];
  is_feasible: boolean;
  feasibility_message: string | null;
}

export interface BudgetSummary {
  total_budget: string;
  currency: string;
  transport_budget: string;
  accommodation_budget: string;
  food_budget: string;
  activities_budget: string;
  price_bucket: BudgetBucket;
  is_feasible: boolean;
}
