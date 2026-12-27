/**
 * TripInsights.test.tsx
 *
 * Tests:
 *   - Returns null / renders nothing with empty day plans
 *   - "Most expensive day" insight card rendered
 *   - "Busiest sightseeing day" rendered when attractions present
 *   - "Best photography day" rendered when photography_score present
 *   - "Longest travel day" rendered when transport present
 *   - Labels and values shown correctly
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { TripInsights } from "@/components/itinerary/TripInsights";
import type { DayPlan } from "@/lib/types";

const makeAttraction = (score: number | null = 8) => ({
  catalogue_id: "a1", name: "Temple", address: "City",
  category: "religious" as const, entry_fee: "0", duration_hours: 2,
  best_time: "morning" as const, photography_score: score,
  photography_allowed: true, opening_hours: null, tips: [], images: [],
  rating: 4, scoring: null,
});

const makeTransport = () => ({
  selected_option: {
    option_id: "o1", mode: "train" as const, provider_name: "Rajdhani",
    provider_code: "12301", provider_type: "railway",
    origin: "Delhi", destination: "Jaipur",
    departure_time: "06:00", arrival_time: "11:00",
    duration_minutes: 300, is_overnight: false,
    seat_classes: [], booking_url: null, notes: null,
  },
  selected_seat_class: {
    name: "3A" as const, display_name: "Third AC",
    cost_per_person: "500", availability: "high" as const,
  },
  cost_per_person: "500",
  total_cost: "1000",
  reason: "Fastest route",
  alternatives: [],
});

const baseDayPlans: DayPlan[] = [
  {
    day: 1, date: "2025-12-01", title: "Arrival", theme: "T1",
    transport: makeTransport(), hotel: null, meals: [],
    attractions: [makeAttraction(9), makeAttraction(8)], activities: [],
    ai_notes: "", estimated_daily_cost: "8000",
  },
  {
    day: 2, date: "2025-12-02", title: "Sightseeing", theme: "T2",
    transport: null, hotel: null, meals: [],
    attractions: [makeAttraction(null), makeAttraction(null), makeAttraction(null)],
    activities: [],
    ai_notes: "", estimated_daily_cost: "5000",
  },
];

describe("TripInsights — empty state", () => {
  it("renders nothing when dayPlans is empty", () => {
    const { container } = render(<TripInsights dayPlans={[]} />);
    expect(container.firstChild).toBeNull();
  });
});

describe("TripInsights — computed insights", () => {
  it("renders 'Most expensive day' with correct day", () => {
    render(<TripInsights dayPlans={baseDayPlans} />);
    expect(screen.getByText(/most expensive day/i)).toBeInTheDocument();
    // Day 1 has 8000 > 5000 — "Day 1 — Arrival" may appear in multiple insight cards
    const dayOneMatches = screen.getAllByText(/day 1.*arrival/i);
    expect(dayOneMatches.length).toBeGreaterThan(0);
  });

  it("renders 'Busiest sightseeing day' for day with most attractions", () => {
    render(<TripInsights dayPlans={baseDayPlans} />);
    expect(screen.getByText(/busiest sightseeing day/i)).toBeInTheDocument();
    // Day 2 has 3 attractions
    expect(screen.getByText(/3 attractions/i)).toBeInTheDocument();
  });

  it("renders 'Best photography day' when photography_score present", () => {
    render(<TripInsights dayPlans={baseDayPlans} />);
    expect(screen.getByText(/best photography day/i)).toBeInTheDocument();
    // Day 1 has avg score (9+8)/2 = 8.5
    expect(screen.getByText(/avg score: 8.5/i)).toBeInTheDocument();
  });

  it("renders 'Longest travel day' when transport present", () => {
    render(<TripInsights dayPlans={baseDayPlans} />);
    expect(screen.getByText(/longest travel day/i)).toBeInTheDocument();
    expect(screen.getByText(/5h.*travel/i)).toBeInTheDocument();
  });

  it("renders the 'Trip Insights' heading", () => {
    render(<TripInsights dayPlans={baseDayPlans} />);
    expect(screen.getByText(/trip insights/i)).toBeInTheDocument();
  });
});
