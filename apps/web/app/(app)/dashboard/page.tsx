"use client";

import { useState, useMemo } from "react";
import {landmarks,destinations} from "@/lib/route";
import Link from "next/link";
import { ROUTES } from "@/routes";
import { useTrips } from "@/hooks";
import { DashboardStats } from "@/components/dashboard/DashboardStats";
import { TripToolbar } from "@/components/dashboard/TripToolbar";
import { TripList } from "@/components/dashboard/TripList";
import { SectionHeader } from "@/components/ux";

export default function DashboardPage() {
  const { data, isLoading, page, setPage, pageSize } = useTrips(9); // 9 per page to fit 3-col grid
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [sortOption, setSortOption] = useState<
    "newest" | "oldest" | "budget_desc" | "budget_asc"
  >("newest");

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
          destinations(trip).toLowerCase().includes(q) ||
          trip.origin_city.toLowerCase().includes(q) ||
          trip.status.toLowerCase().includes(q),
      );
    }

    // Sort
    result.sort((a, b) => {
      switch (sortOption) {
        case "newest":
          return (
            new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
          );
        case "oldest":
          return (
            new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
          );
        case "budget_desc":
          return (
            (parseFloat(b.total_budget) || 0) -
            (parseFloat(a.total_budget) || 0)
          );
        case "budget_asc":
          return (
            (parseFloat(a.total_budget) || 0) -
            (parseFloat(b.total_budget) || 0)
          );
        default:
          return 0;
      }
    });

    return result;
  }, [data?.items, searchQuery, statusFilter, sortOption]);

  return (
    <div className="animate-fade-in space-y-8">
      <header className="panorama">
        <small>VOYAGE AI &nbsp; / &nbsp; TRAVEL COLLECTION</small>
        <h1>My Trips</h1>
        <p>Open a companion to pack, adjust your day or split expenses.</p>
        <Link href={ROUTES.PLAN} id="plan-trip-cta" className="coral">
          ＋ Plan a trip
        </Link>
      </header>
      <DashboardStats trips={filteredTrips} />
      <section className="discover">
        <div className="guide-row"><h2>Explore India</h2><a href="/cities/credits.txt" target="_blank" rel="noreferrer">Photo credits ↗</a></div>
        <div className="destinations">
          {landmarks.map(([city,place])=><Link key={city} href={ROUTES.PLAN+"?city="+city} aria-label={"Plan a trip to "+city}>
            <div style={{backgroundImage:"url(/cities/"+city.toLowerCase()+".webp)"}}/>
            <span>{city}</span><strong>{place}</strong>
          </Link>)}
        </div>
      </section>
      <div className="space-y-5">
        <SectionHeader
          title="Recent Trips"
          description="Search and filter the trips on this page"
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
    </div>
  );
}
