import { Card } from "@/components/common/Card";
import type { TripResponse } from "@/lib/types";

export interface TripHistoryProps {
  trip: TripResponse;
}

export function TripHistory({ trip }: TripHistoryProps) {
  // Mock history events since there is no backend history API yet
  const history = [
    {
      id: 1,
      action: "Trip Created",
      user: "System",
      timestamp: trip.created_at,
    },
    {
      id: 2,
      action: "Status Changed",
      details: `Status updated to ${trip.status}`,
      user: "System",
      timestamp: trip.updated_at,
    }
  ];

  return (
    <Card>
      <Card.Body>
        <h2 className="text-lg font-semibold text-slate-100 mb-4">Activity History</h2>
        
        <div className="space-y-4">
          {history.map((item) => (
            <div key={item.id} className="flex justify-between items-start border-b border-surface-800 pb-4 last:border-0 last:pb-0">
              <div>
                <p className="text-slate-200 font-medium">{item.action}</p>
                {item.details && <p className="text-slate-400 text-sm mt-0.5">{item.details}</p>}
                <p className="text-slate-500 text-xs mt-1">by {item.user}</p>
              </div>
              <div className="text-slate-500 text-xs whitespace-nowrap">
                {new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }).format(new Date(item.timestamp))}
              </div>
            </div>
          ))}
        </div>
      </Card.Body>
    </Card>
  );
}
