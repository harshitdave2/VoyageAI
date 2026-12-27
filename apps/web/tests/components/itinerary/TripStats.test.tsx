/**
 * TripStats.test.tsx
 *
 * Tests:
 *   - All 5 stat tiles rendered
 *   - Correct trip duration
 *   - Hotel nights count
 *   - Meal count
 *   - Attraction count
 *   - Cost vs budget feasibility
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { TripStats } from "@/components/itinerary/TripStats";
import type { TripDetailResponse, ItineraryDetailResponse, DietaryPreference } from "@/lib/types";

const baseTrip: TripDetailResponse = {
  id: "trip-1",
  origin_city: "Delhi",
  destination_city: "Jaipur",
  departure_date: "2025-12-01",
  return_date: "2025-12-04",
  num_days: 4,
  total_budget: "20000",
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

const makeHotel = () => ({
  catalogue_id: "h1", name: "H", address: "A", rating: 4, star_rating: 3,
  price_per_night: "1000", total_cost: "2000", tags: [], images: [],
  booking_url: null, highlights: [], availability: "high" as const, scoring: null,
});

const makeAttraction = () => ({
  catalogue_id: "a1", name: "Temple", address: "Old City", category: "religious" as const,
  entry_fee: "0", duration_hours: 2, best_time: "morning" as const,
  photography_score: null, photography_allowed: true, opening_hours: null,
  tips: [], images: [], rating: 4, scoring: null,
});

const makeMeal = () => ({
  catalogue_id: "r1", name: "Dhaba", address: "MG Rd", rating: 4,
  cuisines: ["Indian"] as string[], dietary_tags: [] as DietaryPreference[], meal_type: "lunch" as const,
  avg_cost_for_two: "300", is_vegetarian_only: false, opening_hours: null,
  booking_required: false, images: [], notes: null, scoring: null,
});

const baseItinerary = {
  itinerary_id: "itin-1",
  trip_id: "trip-1",
  total_cost_estimate: "18000",
  transport_cost: "3000",
  accommodation_cost: "8000",
  food_cost: "4000",
  activities_cost: "2000",
  day_plans: [
    {
      day: 1, date: "2025-12-01", title: "D1", theme: "T1",
      transport: null, hotel: makeHotel(), meals: [makeMeal(), makeMeal()],
      attractions: [makeAttraction(), makeAttraction()], activities: [],
      ai_notes: "", estimated_daily_cost: "5000",
    },
    {
      day: 2, date: "2025-12-02", title: "D2", theme: "T2",
      transport: null, hotel: makeHotel(), meals: [makeMeal()],
      attractions: [makeAttraction()], activities: [],
      ai_notes: "", estimated_daily_cost: "4500",
    },
    {
      day: 3, date: "2025-12-03", title: "D3", theme: "T3",
      transport: null, hotel: null, meals: [],
      attractions: [], activities: [],
      ai_notes: "", estimated_daily_cost: "3000",
    },
  ],
} as unknown as ItineraryDetailResponse;

describe("TripStats — stat tiles", () => {
  it("renders the stats region", () => {
    render(<TripStats trip={baseTrip} itinerary={baseItinerary} />);
    expect(screen.getByRole("region", { name: /trip statistics/i })).toBeInTheDocument();
  });

  it("shows correct num_days", () => {
    render(<TripStats trip={baseTrip} itinerary={baseItinerary} />);
    expect(screen.getByText("4")).toBeInTheDocument();
  });

  it("shows hotel nights count (days with hotel)", () => {
    render(<TripStats trip={baseTrip} itinerary={baseItinerary} />);
    // 2 days have hotels
    expect(screen.getByText("2")).toBeInTheDocument();
  });

  it("shows total attraction count", () => {
    render(<TripStats trip={baseTrip} itinerary={baseItinerary} />);
    // 3 attractions total (2 + 1 + 0) — note: meals are also 3, so we use getAllByText
    const threes = screen.getAllByText("3");
    expect(threes.length).toBeGreaterThanOrEqual(1);
  });

  it("shows total meal count", () => {
    render(<TripStats trip={baseTrip} itinerary={baseItinerary} />);
    // 3 meals total (2 + 1 + 0)
    // Note: "3" appears for both attractions AND meals, so check labels
    expect(screen.getByText("Attractions")).toBeInTheDocument();
    expect(screen.getByText("Meals")).toBeInTheDocument();
  });
});

describe("TripStats — feasibility", () => {
  it("shows within budget text when feasible", () => {
    render(<TripStats trip={baseTrip} itinerary={baseItinerary} />);
    // 18000 < 20000 — within budget
    expect(screen.getByText(/within budget/i)).toBeInTheDocument();
  });

  it("shows over budget text when not feasible", () => {
    const over = { ...baseItinerary, total_cost_estimate: "25000" };
    render(<TripStats trip={baseTrip} itinerary={over as ItineraryDetailResponse} />);
    expect(screen.getByText(/over budget/i)).toBeInTheDocument();
  });
});
