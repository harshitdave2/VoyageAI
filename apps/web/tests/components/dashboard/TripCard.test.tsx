import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { TripCard } from "@/components/dashboard/TripCard";
import type { TripSummary } from "@/lib/types";

const mockTrip: TripSummary = {
  id: "trip-1",
  origin_city: "New York",
  destination_city: "Tokyo",
  departure_date: "2024-05-10T00:00:00Z",
  num_days: 7,
  total_budget: "2500",
  currency: "USD",
  num_travelers: 2,
  status: "pending",
  share_token: null,
  created_at: "2024-01-01T00:00:00Z",
};

describe("TripCard", () => {
  it("renders trip details correctly", () => {
    render(<TripCard trip={mockTrip} />);
    expect(screen.getByText("Tokyo")).toBeInTheDocument();
    expect(screen.getByText("from New York")).toBeInTheDocument();
    expect(screen.getByText(/May 10, 2024/)).toBeInTheDocument();
    expect(screen.getByText("2500 USD")).toBeInTheDocument();
    expect(screen.getByText("2")).toBeInTheDocument(); // travelers
    expect(screen.getByText("Draft")).toBeInTheDocument(); // status badge
  });

  it("renders the correct action button for pending status", () => {
    render(<TripCard trip={{ ...mockTrip, status: "pending" }} />);
    const link = screen.getByRole("link", { name: /Continue Planning/i });
    expect(link).toHaveAttribute("href", "/trips/trip-1");
  });

  it("renders the correct action button for completed status", () => {
    render(<TripCard trip={{ ...mockTrip, status: "completed" }} />);
    const link = screen.getByRole("link", { name: /View Itinerary/i });
    expect(link).toHaveAttribute("href", "/trips/trip-1");
  });
});
