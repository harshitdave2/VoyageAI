import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { TripActions } from "@/components/trip/TripActions";
import type { TripResponse } from "@/lib/types";

// Mock router
vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: vi.fn(),
  }),
}));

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

const defaultProps = {
  trip: mockTrip,
  onDelete: vi.fn().mockResolvedValue(undefined),
  onArchive: vi.fn().mockResolvedValue(undefined),
  onDuplicate: vi.fn().mockResolvedValue(undefined),
  onCancelGeneration: vi.fn().mockResolvedValue(undefined),
  onRetryGeneration: vi.fn().mockResolvedValue(undefined),
};

describe("TripActions", () => {
  it("renders 'Start Generation' and 'Delete' buttons for pending status", () => {
    render(<TripActions {...defaultProps} />);
    expect(screen.getByRole("button", { name: /Start Generation/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Delete/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Edit Trip/i })).toBeInTheDocument();
  });

  it("renders Cancel Generation button for generating status", () => {
    render(<TripActions {...defaultProps} trip={{ ...mockTrip, status: "generating" }} />);
    expect(screen.getByRole("button", { name: /Cancel Generation/i })).toBeInTheDocument();
  });

  it("renders Retry Generation and Delete buttons for failed status", () => {
    render(<TripActions {...defaultProps} trip={{ ...mockTrip, status: "failed" }} />);
    expect(screen.getByRole("button", { name: /Retry Generation/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Delete/i })).toBeInTheDocument();
  });

  it("renders View Itinerary and Archive for completed status", () => {
    render(<TripActions {...defaultProps} trip={{ ...mockTrip, status: "completed" }} />);
    expect(screen.getByRole("button", { name: /View Itinerary/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Archive/i })).toBeInTheDocument();
  });

  it("opens the delete dialog when Delete is clicked", () => {
    render(<TripActions {...defaultProps} />);
    fireEvent.click(screen.getByRole("button", { name: /Delete/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(screen.getByText(/Are you sure you want to delete/i)).toBeInTheDocument();
  });

  it("closes the delete dialog when Cancel is clicked inside the dialog", () => {
    render(<TripActions {...defaultProps} />);
    fireEvent.click(screen.getByRole("button", { name: /Delete/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Cancel/i }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("opens the duplicate dialog when Duplicate is clicked (completed status)", () => {
    render(<TripActions {...defaultProps} trip={{ ...mockTrip, status: "completed" }} />);
    fireEvent.click(screen.getByRole("button", { name: /Duplicate Trip/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(screen.getByText(/Duplicate Trip/i, { selector: "h3" })).toBeInTheDocument();
  });
});
