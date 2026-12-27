/**
 * components/itinerary/index.ts — barrel export.
 *
 * All itinerary presentation components are exported from here.
 * Pages and tests should import from "@/components/itinerary".
 *
 * Architecture rule: No component in this directory makes API calls
 * or reads from Zustand. All data flows in via props from the page controller.
 */

// Leaf components (no sub-component dependencies)
export { HotelCard } from "./HotelCard";
export type { HotelCardProps } from "./HotelCard";

export { TransportCard } from "./TransportCard";
export type { TransportCardProps } from "./TransportCard";

export { MealCard } from "./MealCard";
export type { MealCardProps } from "./MealCard";

export { ActivityCard } from "./ActivityCard";
export type { ActivityCardProps } from "./ActivityCard";

export { DayActivities } from "./DayActivities";
export type { DayActivitiesProps } from "./DayActivities";

export { TimelineDay } from "./TimelineDay";
export type { TimelineDayProps } from "./TimelineDay";

export { BudgetProgress } from "./BudgetProgress";
export type { BudgetProgressProps } from "./BudgetProgress";

export { BudgetDayBreakdown } from "./BudgetDayBreakdown";
export type { BudgetDayBreakdownProps } from "./BudgetDayBreakdown";

// Composite components
export { DayCard } from "./DayCard";
export type { DayCardProps } from "./DayCard";

export { TripHero } from "./TripHero";
export type { TripHeroProps } from "./TripHero";

export { TripStats } from "./TripStats";
export type { TripStatsProps } from "./TripStats";

export { TripTimeline } from "./TripTimeline";
export type { TripTimelineProps } from "./TripTimeline";

export { BudgetPanel } from "./BudgetPanel";
export type { BudgetPanelProps } from "./BudgetPanel";

export { AIInsights } from "./AIInsights";
export type { AIInsightsProps } from "./AIInsights";

export { TripInsights } from "./TripInsights";
export type { TripInsightsProps } from "./TripInsights";

export { ActionBar } from "./ActionBar";
export type { ActionBarProps } from "./ActionBar";

// State components
export { ItinerarySkeleton } from "./ItinerarySkeleton";
export { ItineraryError } from "./ItineraryError";
export type { ItineraryErrorProps } from "./ItineraryError";
export { EmptyItinerary } from "./EmptyItinerary";
export type { EmptyItineraryProps, EmptyItineraryVariant } from "./EmptyItinerary";
