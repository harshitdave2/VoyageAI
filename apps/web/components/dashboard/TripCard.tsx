import {destinations,landmarks} from "@/lib/route";
import Link from "next/link";
import { Card } from "@/components/common/Card";
import { buildTripPath } from "@/routes";
import { TripStatusBadge } from "@/components/trip/TripStatusBadge";
import type { TripSummary, TripStatus } from "@/lib/types";

const formatDate = (iso: string) =>
  new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric" }).format(new Date(iso));

export interface TripCardProps {
  trip: TripSummary;
}

type ActionVariant = "primary" | "secondary" | "danger" | "ghost" | "link";

interface StatusActionConfig {
  label: string;
  routeFn: (tripId: string) => string;
  variant: ActionVariant;
  icon?: string;
}

const statusActionConfig: Record<TripStatus, StatusActionConfig> = {
  pending: {
    label: "Continue Planning",
    routeFn: buildTripPath,
    variant: "primary",
    icon: "✏️",
  },
  generating: {
    label: "Resume Generation",
    routeFn: buildTripPath,
    variant: "primary",
    icon: "⚡",
  },
  completed: {
    label: "View Itinerary",
    routeFn: buildTripPath,
    variant: "primary",
    icon: "🗺️",
  },
  failed: {
    label: "Retry Generation",
    routeFn: buildTripPath,
    variant: "secondary",
    icon: "🔄",
  },
  archived: {
    label: "View Details",
    routeFn: buildTripPath,
    variant: "secondary",
    icon: "📁",
  },
};

export function TripCard({ trip }: TripCardProps) {
  const actionConfig = statusActionConfig[trip.status];

  return (
    <Card className="flex flex-col h-full overflow-hidden transition-all hover:shadow-lg hover:ring-1 hover:ring-brand-500/20 group">
      <div className="p-5 flex-1 flex flex-col">
        <div className="trip-strip" style={landmarks.some(([city])=>city===trip.destination_city)?{backgroundImage:"url(/cities/"+trip.destination_city.toLowerCase()+".webp)"}:undefined} aria-hidden="true" />
        <div className="flex justify-between items-start mb-4 gap-4">
          <div>
            <h3 className="text-lg font-bold text-slate-100 line-clamp-2 break-words group-hover:text-brand-400 transition-colors">
              {destinations(trip)}
            </h3>
            <p className="text-sm text-slate-400">from {trip.origin_city}</p>
          </div>
          <TripStatusBadge status={trip.status} />
        </div>

        {/* Details grid */}
        <div className="grid grid-cols-2 gap-y-3 gap-x-4 text-sm mb-6 flex-1">
          <div>
            <p className="text-slate-500 mb-0.5 text-xs uppercase tracking-wider">Dates</p>
            <p className="text-slate-300 font-medium">
              {formatDate(trip.departure_date)}
              <span className="text-slate-500 text-xs ml-1 font-normal">({trip.num_days} days)</span>
            </p>
          </div>
          <div>
            <p className="text-slate-500 mb-0.5 text-xs uppercase tracking-wider">Budget</p>
            <p className="text-slate-300 font-medium">
              {trip.total_budget} {trip.currency}
            </p>
          </div>
          <div>
            <p className="text-slate-500 mb-0.5 text-xs uppercase tracking-wider">Travelers</p>
            <p className="text-slate-300 font-medium">{trip.num_travelers}</p>
          </div>
          <div>
            <p className="text-slate-500 mb-0.5 text-xs uppercase tracking-wider">Created</p>
            <p className="text-slate-300 font-medium">
            {new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric" }).format(new Date(trip.created_at))}
          </p>
          </div>
        </div>

        {/* Action button */}
        <div className="pt-4 border-t border-surface-800 mt-auto">
          <Link
            href={actionConfig.routeFn(trip.id)}
            className={`w-full inline-flex items-center justify-center gap-2 rounded-lg font-medium h-10 px-4 text-sm transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 focus-visible:ring-offset-surface-950 select-none ${
              actionConfig.variant === "primary"
                ? "bg-brand-600 text-white shadow-elevation-1 shadow-brand-500/20 hover:bg-brand-500 active:bg-brand-700"
                : "border border-white/10 bg-surface-800 text-slate-300 hover:bg-surface-700 hover:text-slate-100"
            }`}
          >

            {actionConfig.label}
          </Link>
          <Link href={`/trips/${trip.id}/companion`} className="compass-link">Open companion ↗</Link>
        </div>
      </div>
    </Card>
  );
}
