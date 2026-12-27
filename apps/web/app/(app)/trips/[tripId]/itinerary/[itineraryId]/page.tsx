/**
 * Itinerary Page — /trips/[tripId]/itinerary/[itineraryId]
 *
 * Phase 9I: Complete AI itinerary experience.
 *
 * Architecture:
 *   - Reads [tripId] and [itineraryId] from URL params.
 *   - Calls useTrip(tripId) for trip metadata.
 *   - Calls useItinerary(itineraryId) for the full plan.
 *   - Acts as a pure controller — all state flows to presentational
 *     components via props. No direct Zustand access in this file.
 *   - Navigates to /trips/{tripId}/generate on "Regenerate".
 *   - Navigates to /dashboard on "Back".
 *
 * States:
 *   loading     → ItinerarySkeleton
 *   trip error  → ItineraryError
 *   itin error  → ItineraryError
 *   no itin     → EmptyItinerary
 *   loaded      → Full layout
 */

"use client";
import {RouteGuide} from "@/components/itinerary/RouteGuide";
import Link from "next/link";

import { tripService } from "@/services/trip.service";
import { useCallback, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useTrip } from "@/hooks/useTrip";
import { useItinerary } from "@/hooks/useItinerary";
import { buildGeneratePath, ROUTES } from "@/routes";

import {
  TripHero,
  TripStats,
  TripTimeline,
  DayCard,
  BudgetPanel,
  AIInsights,
  TripInsights,
  ActionBar,
  ItinerarySkeleton,
  ItineraryError,
  EmptyItinerary,
} from "@/components/itinerary";

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------

export default function ItineraryPage() {
  const params = useParams();
  const router = useRouter();

  const tripId       = params.tripId       as string;
  const itineraryId  = params.itineraryId  as string;

  // ── Data fetching ────────────────────────────────────────────────────────
  const {
    data: trip,
    isLoading: tripLoading,
    error: tripError,
  } = useTrip(tripId);

  const {
    data: itinerary,
    isLoading: itineraryLoading,
    error: itineraryError,
  } = useItinerary(itineraryId);

  const isLoading = tripLoading || itineraryLoading;

  // ── Navigation callbacks ─────────────────────────────────────────────────
  const creating = useRef(false);
  const [problem, setProblem] = useState("");
  const handleRegenerate = useCallback(async () => {
    if (!trip) return router.push(ROUTES.DASHBOARD);
    if (trip.status === "pending") return router.push(buildGeneratePath(tripId));
    if (creating.current) return;
    creating.current = true;
    setProblem("");
    try {
      // Keep the original itinerary available if the new generation fails.
      const { origin_city, destination_city, additional_destinations, stop_days, preferred_departure, departure_date, return_date,
        num_days, total_budget, currency, num_travelers, preferences } = trip;
      const copy = await tripService.createTrip({
        origin_city, destination_city, additional_destinations, stop_days, preferred_departure, departure_date, return_date,
        num_days, total_budget, currency, num_travelers, preferences,
      });
      router.push(buildGeneratePath(copy.trip_id));
    } catch {
      creating.current = false;
      setProblem("Could not create a new plan. Check that the travel dates are still in the future.");
    }
  }, [router, tripId, trip]);

  const handleBack = useCallback(() => {
    router.push(ROUTES.DASHBOARD);
  }, [router]);

  // ── Loading state ────────────────────────────────────────────────────────
  if (isLoading) {
    return <ItinerarySkeleton />;
  }

  // ── Trip error ───────────────────────────────────────────────────────────
  if (tripError) {
    return (
      <ItineraryError
        error={tripError}
        onPrimary={handleRegenerate}
        onSecondary={handleBack}
      />
    );
  }

  // ── Itinerary error ──────────────────────────────────────────────────────
  if (itineraryError) {
    return (
      <ItineraryError
        error={itineraryError}
        onPrimary={handleRegenerate}
        onSecondary={handleBack}
      />
    );
  }

  // ── No itinerary data ────────────────────────────────────────────────────
  if (!itinerary) {
    return (
      <div className="space-y-6">
        <EmptyItinerary
          variant="none"
          destination={trip?.destination_city}
          onGenerate={handleRegenerate}
          onBack={handleBack}
        />
      </div>
    );
  }

  // ── No trip data (should not happen alongside itinerary, but defensive) ──
  if (!trip) {
    return (
      <ItineraryError
        error={null}
        onPrimary={handleRegenerate}
        onSecondary={handleBack}
      />
    );
  }

  // ── Currency from trip ───────────────────────────────────────────────────
  const currency = trip.currency ?? "INR";

  // ── Full loaded layout ───────────────────────────────────────────────────
  return (
    <>
      <div className="animate-fade-in space-y-6">
        {itinerary.generation_meta?.model?.startsWith("mock") && (
          <p className="rounded-xl border border-amber-400/30 bg-amber-400/10 p-4 text-sm text-amber-200">Sample itinerary · Places, times and prices are illustrative. Verify details before travelling.</p>
        )}
        {problem && <p role="alert" className="text-amber-200">{problem}</p>}
        {/* Full-width hero */}
        <TripHero
          trip={trip}
          itinerary={itinerary}
          onRegenerate={handleRegenerate}
        />

        <p className="text-sm text-slate-400">Regenerating creates a separate trip and keeps this plan saved. Transport and costs are estimates.</p>
        {/* Quick stats row */}
      <Link className="compass-link" href={`/trips/${tripId}/companion`}>Open trip companion · Days, maps, expenses & journal ↗</Link>
        <TripStats trip={trip} itinerary={itinerary} />

        <RouteGuide trip={trip} />
        {/* Main grid: sidebar + day cards */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">

          {/* ── Sidebar: day navigator + transport summary ────────────────── */}
          <aside className="space-y-6 lg:col-span-1">
            <TripTimeline dayPlans={itinerary.day_plans} />

            {/* Outbound transport */}
            {!trip.legs?.length && itinerary.outbound_transport && (
              <section aria-label="Outbound journey">
                <h2 className="mb-3 px-1 text-xs font-semibold uppercase tracking-widest text-slate-500">
                  Outbound Journey
                </h2>
                {/* We import TransportCard directly here to keep sidebar lean */}
                <div className="rounded-2xl border border-white/5 bg-surface-900/70 p-3">
                  <div className="space-y-1 text-xs text-slate-400">
                    <p className="font-medium text-slate-200">
                      {itinerary.outbound_transport.selected_option.provider_name}
                    </p>
                    <p>
                      {itinerary.outbound_transport.selected_option.origin}
                      {" → "}
                      {itinerary.outbound_transport.selected_option.destination}
                    </p>
                    <p className="font-semibold text-brand-300">
                      {currency === "INR" ? "₹" : currency}
                      {Number(itinerary.outbound_transport.total_cost).toLocaleString()}
                    </p>
                  </div>
                </div>
              </section>
            )}
          </aside>

          {/* ── Main column: day cards ────────────────────────────────────── */}
          <main className="space-y-4 lg:col-span-3" aria-label="Itinerary day plans">
            {itinerary.day_plans.length === 0 ? (
              <EmptyItinerary
                variant="none"
                destination={trip.destination_city}
                onGenerate={handleRegenerate}
              />
            ) : (
              itinerary.day_plans.map((plan) => (
                <DayCard
                  key={plan.day}
                  plan={plan}
                  currency={currency}
                  defaultExpanded={plan.day === 1}
                />
              ))
            )}
          </main>
        </div>

        {/* Budget breakdown */}
        <BudgetPanel
          budget={itinerary.budget_allocation}
          totalCostEstimate={itinerary.total_cost_estimate}
          currency={currency}
        />

        {/* AI explanation + metadata */}
        <AIInsights
          aiExplanation={itinerary.ai_explanation}
          generationMeta={itinerary.generation_meta}
        />

        {/* Computed insight cards */}
        <TripInsights dayPlans={itinerary.day_plans} currency={currency} />

        {/* Bottom padding for action bar */}
        <div className="h-4" aria-hidden="true" />
      </div>

      {/* Sticky action bar */}
      <ActionBar
        onRegenerate={handleRegenerate}
        onBack={handleBack}
        onPrint={() => window.print()}
      />
    </>
  );
}
