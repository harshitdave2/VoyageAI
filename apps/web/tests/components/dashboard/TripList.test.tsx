import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { TripList } from "@/components/dashboard/TripList";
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

describe("TripList", () => {
  it("renders loading skeletons when isLoading is true", () => {
    const { container } = render(
      <TripList
        trips={[]}
        isLoading={true}
        page={1}
        pageSize={10}
        total={0}
        hasNext={false}
        hasPrev={false}
        onPageChange={vi.fn()}
      />
    );
    expect(container.querySelector('[aria-busy="true"]')).toBeInTheDocument();
  });

  it("renders empty state when no trips", () => {
    render(
      <TripList
        trips={[]}
        isLoading={false}
        page={1}
        pageSize={10}
        total={0}
        hasNext={false}
        hasPrev={false}
        onPageChange={vi.fn()}
      />
    );
    expect(screen.getByText("Ready for your next adventure?")).toBeInTheDocument();
  });

  it("renders trips and pagination", () => {
    const onPageChange = vi.fn();
    render(
      <TripList
        trips={[mockTrip]}
        isLoading={false}
        page={2}
        pageSize={1}
        total={3}
        hasNext={true}
        hasPrev={true}
        onPageChange={onPageChange}
      />
    );
    
    expect(screen.getByText("Tokyo")).toBeInTheDocument();
    
    const prevButton = screen.getByRole("button", { name: /Previous/i });
    const nextButton = screen.getByRole("button", { name: /Next/i });
    
    expect(prevButton).not.toBeDisabled();
    expect(nextButton).not.toBeDisabled();
    
    fireEvent.click(prevButton);
    expect(onPageChange).toHaveBeenCalledWith(1);
  });
});
