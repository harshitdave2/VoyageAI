import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { TripTimeline } from "@/components/trip/TripTimeline";
import type { TripResponse } from "@/lib/types";

const mockTrip: TripResponse = {
  id: "test-trip-123",
  origin_city: "New York",
  destination_city: "London",
  departure_date: "2024-05-10",
  return_date: "2024-05-20",
  num_days: 10,
  total_budget: "5000",
  currency: "USD",
  num_travelers: 2,
  status: "pending",
  share_token: null,
  created_at: "2024-01-01T00:00:00Z",
  updated_at: "2024-01-02T00:00:00Z",
  is_public: false,
  preferences: {
    transport_modes: [],
    accommodation_style: "mid_range",
    dietary: [],
    interests: [],
    pace: "moderate",
    preferred_seat_class: null,
    mobility_notes: null,
  },
};

describe("TripTimeline", () => {
  it("renders 'Status Timeline' heading", () => {
    render(<TripTimeline trip={mockTrip} />);
    expect(screen.getByText(/Status Timeline/i)).toBeInTheDocument();
  });

  it("renders 'Trip Created' event for pending trip", () => {
    render(<TripTimeline trip={mockTrip} />);
    expect(screen.getByText(/Trip Created/i)).toBeInTheDocument();
  });

  it("does NOT render 'Generation Started' for pending trip", () => {
    render(<TripTimeline trip={mockTrip} />);
    expect(screen.queryByText(/Generation Started/i)).not.toBeInTheDocument();
  });

  it("renders 'Generation Started' event for generating trip", () => {
    render(<TripTimeline trip={{ ...mockTrip, status: "generating" }} />);
    expect(screen.getByText(/Generation Started/i)).toBeInTheDocument();
  });

  it("renders 'Itinerary Ready' event for completed trip", () => {
    render(<TripTimeline trip={{ ...mockTrip, status: "completed" }} />);
    expect(screen.getByText(/Itinerary Ready/i)).toBeInTheDocument();
    expect(screen.getByText(/Generation Started/i)).toBeInTheDocument();
  });

  it("renders 'Generation Failed' for failed trip", () => {
    render(<TripTimeline trip={{ ...mockTrip, status: "failed" }} />);
    expect(screen.getByText(/Generation Failed/i)).toBeInTheDocument();
  });

  it("renders 'Trip Archived' for archived trip", () => {
    render(<TripTimeline trip={{ ...mockTrip, status: "archived" }} />);
    expect(screen.getByText(/Trip Archived/i)).toBeInTheDocument();
  });
});
