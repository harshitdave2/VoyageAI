import { Card } from "@/components/common/Card";
import type { TripResponse } from "@/lib/types";

export interface TripSummaryProps {
  trip: TripResponse;
}

const formatDate = (iso: string) =>
  new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric" }).format(new Date(iso));

export function TripSummary({ trip }: TripSummaryProps) {
  return (
    <Card>
      <Card.Body className="space-y-6">
        <h2 className="text-lg font-semibold text-slate-100">Trip Summary</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-6">
          <div>
            <p className="text-slate-500 mb-1 text-xs uppercase tracking-wider font-medium">Dates</p>
            <p className="text-slate-200 font-medium">{formatDate(trip.departure_date)}</p>
            {trip.return_date && (
              <p className="text-slate-400 text-sm mt-0.5">to {formatDate(trip.return_date)}</p>
            )}
          </div>
          <div>
            <p className="text-slate-500 mb-1 text-xs uppercase tracking-wider font-medium">Budget</p>
            <p className="text-slate-200 font-medium">{trip.total_budget} {trip.currency}</p>
          </div>
          <div>
            <p className="text-slate-500 mb-1 text-xs uppercase tracking-wider font-medium">Travelers</p>
            <p className="text-slate-200 font-medium">{trip.num_travelers}</p>
          </div>
          <div>
            <p className="text-slate-500 mb-1 text-xs uppercase tracking-wider font-medium">Pace</p>
            <p className="text-slate-200 font-medium capitalize">{trip.preferences.pace}</p>
          </div>
        </div>

        <div className="pt-4 border-t border-surface-800 grid grid-cols-1 sm:grid-cols-2 gap-6">
          <div>
            <p className="text-slate-500 mb-1 text-xs uppercase tracking-wider font-medium">Accommodation</p>
            <p className="text-slate-300 text-sm capitalize">{trip.preferences.accommodation_style.replace("_", " ")}</p>
          </div>
          <div>
            <p className="text-slate-500 mb-1 text-xs uppercase tracking-wider font-medium">Transport</p>
            <p className="text-slate-300 text-sm capitalize">
              {trip.preferences.transport_modes.join(", ") || "None selected"}
            </p>
          </div>
        </div>
      </Card.Body>
    </Card>
  );
}
