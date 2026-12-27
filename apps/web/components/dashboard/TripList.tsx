import Link from "next/link";
import { TripCard } from "./TripCard";
import { EmptyState } from "@/components/ui/EmptyState";
import { CardSkeleton } from "@/components/ui/CardSkeleton";
import { Button } from "@/components/ui/Button";
import { ROUTES } from "@/routes";
import type { TripSummary } from "@/lib/types";

export interface TripListProps {
  trips: TripSummary[];
  isLoading: boolean;
  page: number;
  pageSize: number;
  total: number;
  hasNext: boolean;
  hasPrev: boolean;
  onPageChange: (newPage: number) => void;
}

export function TripList({
  trips,
  isLoading,
  page,
  pageSize,
  total,
  hasNext,
  hasPrev,
  onPageChange,
}: TripListProps) {
  if (isLoading) {
    return (
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3" aria-busy="true" aria-label="Loading trips">
        {Array.from({ length: pageSize }).map((_, i) => (
          <CardSkeleton key={i} />
        ))}
      </div>
    );
  }

  if (trips.length === 0) {
    return (
      <EmptyState
        variant="dashed"
        icon="✨"
        title="Ready for your next adventure?"
        description="Create your first AI-powered itinerary and let VoyageAI plan everything for you. From flights to hotels to daily activities, we've got you covered."
        action={
          <Link
            href={ROUTES.PLAN}
            className="mt-2 inline-flex items-center justify-center gap-2 rounded-lg font-medium h-10 px-4 text-sm bg-brand-600 text-white shadow-elevation-1 shadow-brand-500/20 hover:bg-brand-500 active:bg-brand-700 transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 focus-visible:ring-offset-surface-950"
          >
            Plan your first trip
          </Link>
        }
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {trips.map((trip) => (
          <TripCard key={trip.id} trip={trip} />
        ))}
      </div>

      {/* Pagination Controls */}
      {(hasPrev || hasNext) && (
        <div className="flex items-center justify-between border-t border-surface-800 pt-6 mt-8">
          <div className="text-sm text-slate-400">
            Showing <span className="font-medium text-slate-200">{(page - 1) * pageSize + 1}</span> to{" "}
            <span className="font-medium text-slate-200">{Math.min(page * pageSize, total)}</span> of{" "}
            <span className="font-medium text-slate-200">{total}</span> trips
          </div>
          <div className="flex gap-2">
            <Button
              variant="secondary"
              disabled={!hasPrev}
              onClick={() => onPageChange(page - 1)}
            >
              Previous
            </Button>
            <Button
              variant="secondary"
              disabled={!hasNext}
              onClick={() => onPageChange(page + 1)}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
