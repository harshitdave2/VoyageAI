"use client";

import { useState, useMemo } from "react";
import Link from "next/link";
import { ROUTES } from "@/routes";
import { useTrips } from "@/hooks";
import { DashboardStats } from "@/components/dashboard/DashboardStats";
import { TripToolbar } from "@/components/dashboard/TripToolbar";
import { TripList } from "@/components/dashboard/TripList";
import { EmptyState, SectionHeader } from "@/components/ux";

export default function DashboardPage() {
  const { data, isLoading, page, setPage, pageSize } = useTrips(9); // 9 per page to fit 3-col grid
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [sortOption, setSortOption] = useState<"newest" | "oldest" | "budget_desc" | "budget_asc">("newest");

  // Derive totals from paginated meta (not from filtered items)
  const totalTrips = data?.meta.total || 0;
  const hasNext = page * pageSize < totalTrips;
  const hasPrev = page > 1;

  // Apply client-side filtering and sorting on the current page's data
  const filteredTrips = useMemo(() => {
    const rawTrips = data?.items ?? [];
    let result = [...rawTrips];

    // Status filter
    if (statusFilter !== "all") {
      result = result.filter((trip) => trip.status === statusFilter);
    }

    // Search filter across multiple fields
    if (searchQuery.trim() !== "") {
      const q = searchQuery.toLowerCase();
      result = result.filter(
        (trip) =>
          trip.destination_city.toLowerCase().includes(q) ||
          trip.origin_city.toLowerCase().includes(q) ||
          trip.status.toLowerCase().includes(q)
      );
    }

    // Sort
    result.sort((a, b) => {
      switch (sortOption) {
        case "newest":
          return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
        case "oldest":
          return new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
        case "budget_desc":
          return (parseFloat(b.total_budget) || 0) - (parseFloat(a.total_budget) || 0);
        case "budget_asc":
          return (parseFloat(a.total_budget) || 0) - (parseFloat(b.total_budget) || 0);
        default:
          return 0;
      }
    });

    return result;
  }, [data?.items, searchQuery, statusFilter, sortOption]);

  return (
    <div className="animate-fade-in space-y-8">
      {/* ── Dashboard Header ─────────────────────────────────────────── */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">My Trips</h1>
          <p className="mt-1 text-sm text-slate-400">
            Your AI-powered itineraries will appear here.
          </p>
        </div>
        <Link
          href={ROUTES.PLAN}
          id="plan-trip-cta"
          className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 to-brand-500 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-brand-500/25 transition-all hover:shadow-brand-500/40 hover:scale-105 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 focus-visible:ring-offset-surface-950 shrink-0"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <line x1="12" y1="5" x2="12" y2="19" />
            <line x1="5" y1="12" x2="19" y2="12" />
          </svg>
          Plan a trip
        </Link>
      </div>

      {/* ── Dashboard Stats ──────────────────────────────────────────── */}
      <DashboardStats trips={filteredTrips} />

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
        {/* ── Main Column (Trips) ──────────────────────────────────────── */}
        <div className="space-y-6 lg:col-span-2">
          <SectionHeader
            title="Recent Trips"
            description="Manage your planned itineraries"
          />

          <TripToolbar
            searchQuery={searchQuery}
            onSearchChange={setSearchQuery}
            statusFilter={statusFilter}
            onStatusChange={setStatusFilter}
            sortOption={sortOption}
            onSortChange={setSortOption}
          />

          <section aria-labelledby="trips-heading">
            <h2 id="trips-heading" className="sr-only">
              Recent Trips List
            </h2>

            <TripList
              trips={filteredTrips}
              isLoading={isLoading}
              page={page}
              pageSize={pageSize}
              total={totalTrips}
              hasNext={hasNext}
              hasPrev={hasPrev}
              onPageChange={setPage}
            />
          </section>
        </div>

        {/* ── Sidebar (Actions & Insights) ─────────────────────────────── */}
        <div className="space-y-8">
          {/* Quick Actions */}
          <div className="space-y-4">
            <SectionHeader title="Quick Actions" />
            <div className="grid grid-cols-2 gap-3">
              <Link
                href={ROUTES.PLAN}
                className="flex flex-col items-center justify-center gap-2 rounded-xl border border-surface-800 bg-surface-900 p-4 text-center transition-colors hover:bg-surface-800 hover:border-brand-500/30"
              >
                <span className="text-2xl" aria-hidden="true">✈️</span>
                <span className="text-sm font-medium text-slate-200">New Trip</span>
              </Link>
              <Link
                href={ROUTES.PROFILE}
                className="flex flex-col items-center justify-center gap-2 rounded-xl border border-surface-800 bg-surface-900 p-4 text-center transition-colors hover:bg-surface-800 hover:border-brand-500/30"
              >
                <span className="text-2xl" aria-hidden="true">⚙️</span>
                <span className="text-sm font-medium text-slate-200">Settings</span>
              </Link>
            </div>
          </div>

          {/* Travel Insights */}
          <div className="space-y-4">
            <SectionHeader title="Travel Insights" />
            <EmptyState
              icon="💡"
              title="No insights yet"
              description="Complete a trip to unlock AI-powered travel patterns and suggestions."
              compact
            />
          </div>
        </div>
      </div>
    </div>
  );
}
