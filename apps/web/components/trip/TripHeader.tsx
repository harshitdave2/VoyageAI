import {destinations} from "@/lib/route";
import { TripStatusBadge } from "./TripStatusBadge";
import type { TripResponse } from "@/lib/types";

export interface TripHeaderProps {
  trip: TripResponse;
}

const formatDate = (iso: string) =>
  new Intl.DateTimeFormat("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
  }).format(new Date(iso));

export function TripHeader({ trip }: TripHeaderProps) {
  return (
    <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-surface-800 pb-6">
      {/* Left: title + metadata */}
      <div>
        <div className="flex items-center gap-3 mb-2">
          <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            Trip to {destinations(trip)}
          </h1>
          <TripStatusBadge status={trip.status} />
        </div>
        <p className="text-slate-400">
          From {trip.origin_city} &bull;{" "}
          <span className="text-slate-300 font-medium">{trip.num_days}</span>{" "}
          days
        </p>
      </div>

      {/* Right: date range */}
      <div className="flex flex-col items-start md:items-end gap-1 text-sm text-slate-400">
        <span className="text-slate-300 font-medium">
          {formatDate(trip.departure_date)}
        </span>
        {trip.return_date && (
          <span className="text-slate-500">
            to {formatDate(trip.return_date)}
          </span>
        )}
        <span className="text-xs text-slate-600 mt-1">
          {trip.num_travelers} traveler{trip.num_travelers !== 1 ? "s" : ""}
        </span>
      </div>
    </div>
  );
}
