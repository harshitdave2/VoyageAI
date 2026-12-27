import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { DashboardStats } from "@/components/dashboard/DashboardStats";
import type { TripSummary } from "@/lib/types";

const mockTrips: TripSummary[] = [
  {
    id: "1",
    origin_city: "NYC",
    destination_city: "Paris",
    departure_date: "2024-10-01",
    num_days: 5,
    total_budget: "1000",
    currency: "USD",
    num_travelers: 2,
    status: "completed",
    share_token: null,
    created_at: "2024-01-01T00:00:00Z",
  },
  {
    id: "2",
    origin_city: "NYC",
    destination_city: "London",
    departure_date: "2024-11-01",
    num_days: 3,
    total_budget: "500",
    currency: "USD",
    num_travelers: 1,
    status: "generating",
    share_token: null,
    created_at: "2024-01-02T00:00:00Z",
  },
];

describe("DashboardStats", () => {
  it("displays stat labels for loaded trips", () => {
    render(<DashboardStats trips={mockTrips} />);

    expect(screen.getByText("Trips on this page")).toBeInTheDocument();
    expect(screen.getByText("Completed on this page")).toBeInTheDocument();
    expect(screen.getByText("Active on this page")).toBeInTheDocument();
    expect(screen.getByText("Budget on this page")).toBeInTheDocument();
  });

  it("shows total trip count on page", () => {
    render(<DashboardStats trips={mockTrips} />);
    expect(screen.getByText("2")).toBeInTheDocument(); // total trips
  });

  it("shows total budget on page", () => {
    render(<DashboardStats trips={mockTrips} />);
    expect(screen.getByText("1500")).toBeInTheDocument();
  });

  it("renders correctly with no trips", () => {
    render(<DashboardStats trips={[]} />);
    expect(screen.getByText("Trips on this page")).toBeInTheDocument();
    const zeros = screen.getAllByText("0");
    expect(zeros.length).toBeGreaterThanOrEqual(3);
  });
});
