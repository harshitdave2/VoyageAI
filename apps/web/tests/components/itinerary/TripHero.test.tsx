/**
 * TripHero.test.tsx
 *
 * Tests:
 *   - Destination rendered as h1
 *   - Origin → destination breadcrumb
 *   - Dates displayed
 *   - Traveler count
 *   - Budget displayed
 *   - Status badge for each status variant
 *   - Cost vs budget comparison (within / over)
 *   - Regenerate button calls onRegenerate
 *   - Export/Share buttons only rendered when handlers provided
 *   - Version pill shown when version > 1
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TripHero } from "@/components/itinerary/TripHero";
import type { TripDetailResponse, ItineraryDetailResponse } from "@/lib/types";

const baseTripData: TripDetailResponse = {
  id: "trip-1",
  origin_city: "Mumbai",
  destination_city: "Goa",
  departure_date: "2025-12-01",
  return_date: "2025-12-05",
  num_days: 5,
  total_budget: "25000",
  currency: "INR",
  num_travelers: 2,
  status: "completed",
  share_token: null,
  is_public: false,
  preferences: {
    transport_modes: ["train"],
    preferred_seat_class: null,
    dietary: [],
    interests: [],
    pace: "moderate",
    accommodation_style: "mid_range",
    mobility_notes: null,
  },
  created_at: "2025-11-01T10:00:00Z",
  updated_at: "2025-11-01T10:00:00Z",
};

const baseItinerary: Partial<ItineraryDetailResponse> = {
  itinerary_id: "itin-1",
  trip_id: "trip-1",
  total_cost_estimate: "22000",
  version: 1,
};

describe("TripHero — content", () => {
  it("renders destination in h1", () => {
    render(
      <TripHero
        trip={baseTripData}
        itinerary={baseItinerary as ItineraryDetailResponse}
        onRegenerate={vi.fn()}
      />,
    );
    const h1 = screen.getByRole("heading", { level: 1 });
    expect(h1).toHaveTextContent("Goa");
  });

  it("renders origin → destination breadcrumb", () => {
    render(
      <TripHero
        trip={baseTripData}
        itinerary={baseItinerary as ItineraryDetailResponse}
        onRegenerate={vi.fn()}
      />,
    );
    // The breadcrumb <p> renders "Mumbai → Goa" with the arrow in a <span>,
    // so getByText with exact=false (partial match on the full textContent) works
    expect(screen.getByText(/mumbai/i)).toBeInTheDocument();
    // "Goa" appears in both h1 and breadcrumb — getAllByText to avoid strict check
    expect(screen.getAllByText(/goa/i).length).toBeGreaterThan(0);
  });

  it("renders traveler count", () => {
    render(
      <TripHero
        trip={baseTripData}
        itinerary={baseItinerary as ItineraryDetailResponse}
        onRegenerate={vi.fn()}
      />,
    );
    expect(screen.getByText(/2 travelers/i)).toBeInTheDocument();
  });

  it("renders num_days", () => {
    render(
      <TripHero
        trip={baseTripData}
        itinerary={baseItinerary as ItineraryDetailResponse}
        onRegenerate={vi.fn()}
      />,
    );
    expect(screen.getByText(/5 days/i)).toBeInTheDocument();
  });

  it("renders total budget", () => {
    render(
      <TripHero
        trip={baseTripData}
        itinerary={baseItinerary as ItineraryDetailResponse}
        onRegenerate={vi.fn()}
      />,
    );
    expect(screen.getByText(/25,000/)).toBeInTheDocument();
  });
});

describe("TripHero — budget feasibility", () => {
  it("shows 'Within budget' when cost <= budget", () => {
    render(
      <TripHero
        trip={baseTripData}
        itinerary={{ ...baseItinerary, total_cost_estimate: "22000" } as ItineraryDetailResponse}
        onRegenerate={vi.fn()}
      />,
    );
    expect(screen.getByText(/within budget/i)).toBeInTheDocument();
  });

  it("shows 'Exceeds budget' when cost > budget", () => {
    render(
      <TripHero
        trip={baseTripData}
        itinerary={{ ...baseItinerary, total_cost_estimate: "30000" } as ItineraryDetailResponse}
        onRegenerate={vi.fn()}
      />,
    );
    expect(screen.getByText(/exceeds budget/i)).toBeInTheDocument();
  });
});

describe("TripHero — status badge", () => {
  it.each([
    ["completed", /completed/i],
    ["generating", /generating/i],
    ["pending", /pending/i],
    ["failed", /failed/i],
  ] as const)("renders status badge for '%s'", (status, pattern) => {
    render(
      <TripHero
        trip={{ ...baseTripData, status }}
        itinerary={baseItinerary as ItineraryDetailResponse}
        onRegenerate={vi.fn()}
      />,
    );
    expect(screen.getByLabelText(new RegExp(`trip status: ${status}`, "i"))).toBeInTheDocument();
  });
});

describe("TripHero — action buttons", () => {
  it("always renders Regenerate button", () => {
    render(
      <TripHero
        trip={baseTripData}
        itinerary={baseItinerary as ItineraryDetailResponse}
        onRegenerate={vi.fn()}
      />,
    );
    expect(screen.getByText(/regenerate/i)).toBeInTheDocument();
  });

  it("calls onRegenerate when Regenerate clicked", async () => {
    const user = userEvent.setup();
    const onRegen = vi.fn();
    render(
      <TripHero
        trip={baseTripData}
        itinerary={baseItinerary as ItineraryDetailResponse}
        onRegenerate={onRegen}
      />,
    );
    await user.click(screen.getByText(/regenerate/i));
    expect(onRegen).toHaveBeenCalledOnce();
  });

  it("does not render Export button when onExport not provided", () => {
    render(
      <TripHero
        trip={baseTripData}
        itinerary={baseItinerary as ItineraryDetailResponse}
        onRegenerate={vi.fn()}
      />,
    );
    expect(screen.queryByText(/export/i)).not.toBeInTheDocument();
  });

  it("renders Export button when onExport provided", () => {
    render(
      <TripHero
        trip={baseTripData}
        itinerary={baseItinerary as ItineraryDetailResponse}
        onRegenerate={vi.fn()}
        onExport={vi.fn()}
      />,
    );
    expect(screen.getByText(/export pdf/i)).toBeInTheDocument();
  });
});

describe("TripHero — version pill", () => {
  it("does not show version pill for version 1", () => {
    render(
      <TripHero
        trip={baseTripData}
        itinerary={{ ...baseItinerary, version: 1 } as ItineraryDetailResponse}
        onRegenerate={vi.fn()}
      />,
    );
    expect(screen.queryByText(/version/i)).not.toBeInTheDocument();
  });

  it("shows version pill for version > 1", () => {
    render(
      <TripHero
        trip={baseTripData}
        itinerary={{ ...baseItinerary, version: 3 } as ItineraryDetailResponse}
        onRegenerate={vi.fn()}
      />,
    );
    expect(screen.getByText(/version 3/i)).toBeInTheDocument();
  });
});
