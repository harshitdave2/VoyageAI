import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { TripHeader } from "@/components/trip/TripHeader";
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
  updated_at: "2024-01-01T00:00:00Z",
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

describe("TripHeader", () => {
  it("renders the destination city in the title", () => {
    render(<TripHeader trip={mockTrip} />);
    expect(
      screen.getByRole("heading", { name: /Trip to London/i })
    ).toBeInTheDocument();
  });

  it("displays origin city and number of days", () => {
    render(<TripHeader trip={mockTrip} />);
    expect(screen.getByText(/From New York/i)).toBeInTheDocument();
    // Use 'days' text to avoid collision with 'May 10, 2024' in the date column
    expect(screen.getByText(/days/i)).toBeInTheDocument();
  });

  it("displays the traveler count", () => {
    render(<TripHeader trip={mockTrip} />);
    expect(screen.getByText(/2 travelers/i)).toBeInTheDocument();
  });

  it("displays singular 'traveler' for 1 traveler", () => {
    render(<TripHeader trip={{ ...mockTrip, num_travelers: 1 }} />);
    expect(screen.getByText(/1 traveler$/i)).toBeInTheDocument();
  });

  it("renders the status badge", () => {
    render(<TripHeader trip={mockTrip} />);
    // TripStatusBadge renders 'Draft' for pending status
    expect(screen.getByText(/Draft/i)).toBeInTheDocument();
  });

  it("renders the departure date", () => {
    render(<TripHeader trip={mockTrip} />);
    // Intl.DateTimeFormat will render something like 'May 10, 2024'
    expect(screen.getByText(/May 10, 2024/i)).toBeInTheDocument();
  });
});
