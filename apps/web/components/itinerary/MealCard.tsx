/**
 * MealCard — Restaurant / meal recommendation presentation component.
 *
 * Pure presentational — renders a RestaurantRecommendation including
 * name, cuisine, dietary tags, meal type slot, cost, and AI notes.
 */

import type { RestaurantRecommendation } from "@/lib/types";
import { MealType, DietaryPreference } from "@/lib/types";

// ---------------------------------------------------------------------------
// Display helpers
// ---------------------------------------------------------------------------

const MEAL_TYPE_LABELS: Record<string, string> = {
  [MealType.BREAKFAST]: "Breakfast",
  [MealType.BRUNCH]:    "Brunch",
  [MealType.LUNCH]:     "Lunch",
  [MealType.SNACK]:     "Snack",
  [MealType.DINNER]:    "Dinner",
};

const MEAL_TYPE_ICONS: Record<string, string> = {
  [MealType.BREAKFAST]: "🌅",
  [MealType.BRUNCH]:    "🥐",
  [MealType.LUNCH]:     "☀️",
  [MealType.SNACK]:     "🍎",
  [MealType.DINNER]:    "🌙",
};

const DIETARY_TAG_STYLES: Record<string, string> = {
  [DietaryPreference.VEGETARIAN]:     "bg-success-900/40 text-success-300 border-success-500/20",
  [DietaryPreference.VEGAN]:          "bg-success-900/60 text-success-200 border-success-400/30",
  [DietaryPreference.JAIN]:           "bg-success-900/40 text-success-300 border-success-500/20",
  [DietaryPreference.HALAL]:          "bg-accent-300/10 text-accent-300 border-accent-500/20",
  [DietaryPreference.NON_VEGETARIAN]: "bg-danger-900/30 text-danger-300 border-danger-500/20",
  [DietaryPreference.GLUTEN_FREE]:    "bg-surface-800 text-slate-400 border-surface-700",
  [DietaryPreference.DAIRY_FREE]:     "bg-surface-800 text-slate-400 border-surface-700",
};

// ---------------------------------------------------------------------------
// MealCard
// ---------------------------------------------------------------------------

export interface MealCardProps {
  restaurant: RestaurantRecommendation;
  currency?: string;
}

export function MealCard({ restaurant, currency = "INR" }: MealCardProps) {
  const currencySymbol = currency === "INR" ? "₹" : currency;
  const mealLabel = MEAL_TYPE_LABELS[restaurant.meal_type] ?? restaurant.meal_type;
  const mealIcon  = MEAL_TYPE_ICONS[restaurant.meal_type]  ?? "🍽️";

  return (
    <article
      className="rounded-xl border border-white/5 bg-surface-900/60 p-4 transition-colors hover:border-brand-500/20"
      aria-label={`${mealLabel}: ${restaurant.name}`}
    >
      {/* Meal type badge + header */}
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-2.5">
          <span className="mt-0.5 text-lg" role="img" aria-label={mealLabel}>{mealIcon}</span>
          <div className="min-w-0">
            <p className="text-xs font-medium uppercase tracking-wide text-brand-400">
              {mealLabel}
            </p>
            <h4 className="truncate text-sm font-semibold text-slate-100">{restaurant.name}</h4>
            <p className="mt-0.5 truncate text-xs text-slate-400">{restaurant.address}</p>
          </div>
        </div>

        {/* Cost + rating */}
        <div className="flex-shrink-0 text-right">
          <p className="text-sm font-bold text-brand-300">
            {currencySymbol}{Number(restaurant.avg_cost_for_two).toLocaleString()}
            <span className="ml-1 text-xs font-normal text-slate-400">for 2</span>
          </p>
          {restaurant.rating > 0 && (
            <p className="flex items-center justify-end gap-0.5 text-xs text-slate-400">
              <svg className="h-3 w-3 text-accent-400" fill="currentColor" viewBox="0 0 20 20" aria-hidden="true">
                <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
              </svg>
              {restaurant.rating.toFixed(1)}
            </p>
          )}
        </div>
      </div>

      {/* Cuisines */}
      {restaurant.cuisines.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {restaurant.cuisines.map((c) => (
            <span
              key={c}
              className="rounded-full bg-surface-800 px-2 py-0.5 text-xs capitalize text-slate-400"
            >
              {c}
            </span>
          ))}
        </div>
      )}

      {/* Dietary tags */}
      {restaurant.dietary_tags.length > 0 && (
        <div className="mt-1.5 flex flex-wrap gap-1.5" role="list" aria-label="Dietary options">
          {restaurant.dietary_tags.map((tag) => (
            <span
              key={tag}
              role="listitem"
              className={`rounded-full border px-2 py-0.5 text-xs capitalize ${DIETARY_TAG_STYLES[tag] ?? "bg-surface-800 text-slate-400 border-surface-700"}`}
            >
              {tag.replace("_", " ")}
            </span>
          ))}
        </div>
      )}

      {/* Meta row */}
      <div className="mt-2 flex flex-wrap gap-3 text-xs text-slate-500">
        {restaurant.is_vegetarian_only && (
          <span className="flex items-center gap-1 text-success-400">
            <span className="inline-block h-2 w-2 rounded-full bg-success-400" aria-hidden="true" />
            Pure veg
          </span>
        )}
        {restaurant.booking_required && (
          <span>📅 Reservation required</span>
        )}
        {restaurant.opening_hours && (
          <span>🕐 {restaurant.opening_hours}</span>
        )}
      </div>

      {/* AI notes */}
      {restaurant.notes && (
        <p className="mt-2 text-xs italic text-slate-400">
          <span className="not-italic font-medium text-brand-400">Tip: </span>
          {restaurant.notes}
        </p>
      )}
    </article>
  );
}
