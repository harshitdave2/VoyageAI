import { Card } from "@/components/common/Card";
import type { TripResponse } from "@/lib/types";

export interface TripTimelineProps {
  trip: TripResponse;
}

const formatDate = (iso: string) =>
  new Intl.DateTimeFormat("en-US", { 
    month: "short", 
    day: "numeric", 
    year: "numeric",
    hour: "numeric",
    minute: "2-digit"
  }).format(new Date(iso));

export function TripTimeline({ trip }: TripTimelineProps) {
  // Mock timeline events based on trip status for Phase 9L
  // In a real app, this would come from a backend history table.
  const events = [
    {
      id: 1,
      title: "Trip Created",
      description: "Initial preferences and details saved.",
      timestamp: trip.created_at,
      status: "completed",
    },
  ];

  if (trip.status !== "pending") {
    events.unshift({
      id: 2,
      title: "Generation Started",
      description: "Sent to AI for itinerary generation.",
      timestamp: trip.updated_at,
      status: trip.status === "generating" ? "current" : "completed",
    });
  }

  if (trip.status === "completed") {
    events.unshift({
      id: 3,
      title: "Itinerary Ready",
      description: "AI successfully generated the itinerary.",
      timestamp: trip.updated_at,
      status: "completed",
    });
  } else if (trip.status === "failed") {
    events.unshift({
      id: 3,
      title: "Generation Failed",
      description: "An error occurred during generation.",
      timestamp: trip.updated_at,
      status: "failed",
    });
  } else if (trip.status === "archived") {
    events.unshift({
      id: 4,
      title: "Trip Archived",
      description: "Trip moved to archive.",
      timestamp: trip.updated_at,
      status: "completed",
    });
  }

  return (
    <Card>
      <Card.Body>
        <h2 className="text-lg font-semibold text-slate-100 mb-6">Status Timeline</h2>
        
        <div className="relative pl-6 space-y-6">
          {/* Vertical line connecting timeline items */}
          <div className="absolute left-2.5 top-2 bottom-2 w-[2px] bg-surface-700" />
          
          {events.map((event) => (
            <div key={event.id} className="relative">
              {/* Timeline dot */}
              <div 
                className={`absolute -left-6 w-3 h-3 rounded-full mt-1.5 border-2 ${
                  event.status === "current" 
                    ? "bg-brand-500 border-brand-900 animate-pulse" 
                    : event.status === "failed"
                    ? "bg-rose-500 border-rose-900"
                    : "bg-emerald-500 border-emerald-900"
                }`}
              />
              
              <div className="flex flex-col">
                <h3 className="text-slate-200 font-medium">{event.title}</h3>
                <p className="text-slate-400 text-sm mt-0.5">{event.description}</p>
                <span className="text-slate-500 text-xs mt-1">
                  {formatDate(event.timestamp)}
                </span>
              </div>
            </div>
          ))}
        </div>
      </Card.Body>
    </Card>
  );
}
