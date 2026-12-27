/**
 * DayStreamCard.test.tsx
 *
 * Tests:
 *   - Renders day number and title
 *   - Renders theme
 *   - Renders estimated cost
 *   - Renders hotel when present
 *   - Renders transport when present
 *   - Renders activities
 *   - Renders meals
 *   - Renders ai_notes
 *   - Handles null hotel gracefully (no crash)
 *   - Handles null transport gracefully
 *   - Handles empty activities
 *   - Handles empty meals
 *   - Article element has accessible label
 *   - Unique IDs when multiple cards rendered
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { DayStreamCard } from "@/components/generation/DayStreamCard";
import type { DayChunk } from "@/lib/types";

// ---------------------------------------------------------------------------
// Fixtures
// ---------------------------------------------------------------------------

function makeDay(overrides: Partial<DayChunk["data"]> = {}): DayChunk {
  return {
    type: "day",
    day: 1,
    data: {
      day: 1,
      date: "2026-07-01",
      title: "Arrive in Goa",
      theme: "Beach Arrival",
      transport: {
        selected_option: {
          option_id: "opt-1",
          mode: "flight",
          provider_name: "Air India",
          provider_code: "AI",
          provider_type: "airline",
          origin: "Mumbai",
          destination: "Goa",
          departure_time: "09:00",
          arrival_time: "10:10",
          duration_minutes: 70,
          is_overnight: false,
          seat_classes: [],
          booking_url: null,
          notes: null,
        },
        selected_seat_class: {
          name: "economy",
          display_name: "Economy",
          cost_per_person: "5000",
          availability: "high",
        },
        cost_per_person: "5000",
        total_cost: "5000",
        reason: "Best option",
        alternatives: [],
      },
      hotel: {
        catalogue_id: "hotel-1",
        name: "Taj Fisherman's Wharf",
        address: "Calangute, Goa",
        rating: 4.5,
        star_rating: 5,
        price_per_night: "12000",
        total_cost: "24000",
        tags: [],
        images: [],
        booking_url: null,
        highlights: [],
        availability: "high",
        scoring: null,
      },
      meals: [
        {
          catalogue_id: "rest-1",
          name: "The Fish Curry House",
          address: "Calangute",
          rating: 4.2,
          cuisines: ["Goan"],
          dietary_tags: [],
          meal_type: "dinner",
          avg_cost_for_two: "1600",
          is_vegetarian_only: false,
          opening_hours: null,
          booking_required: false,
          images: [],
          notes: null,
          scoring: null,
        },
      ],
      attractions: [],
      activities: [
        {
          sequence: 1,
          time: "16:00",
          activity_type: "check_in",
          title: "Check in to hotel",
          description: "Check in and freshen up",
          duration_minutes: 30,
          cost: "0",
          location: "Calangute",
          notes: null,
        },
      ],
      ai_notes: "Great beach destination with amazing seafood.",
      estimated_daily_cost: "18000",
      ...overrides,
    },
  };
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

describe("DayStreamCard — basic rendering", () => {
  it("renders the day number", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    expect(screen.getByText("Day 1")).toBeInTheDocument();
  });

  it("renders the day title", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    expect(screen.getByRole("heading", { name: /arrive in goa/i })).toBeInTheDocument();
  });

  it("renders the theme", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    expect(screen.getByText("Beach Arrival")).toBeInTheDocument();
  });

  it("renders the estimated daily cost", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    // formatted as INR currency
    expect(screen.getByText(/18,000/)).toBeInTheDocument();
  });
});

describe("DayStreamCard — hotel", () => {
  it("renders hotel name when present", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    expect(screen.getByText("Taj Fisherman's Wharf")).toBeInTheDocument();
  });

  it("renders hotel address when present", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    expect(screen.getByText("Calangute, Goa")).toBeInTheDocument();
  });

  it("does NOT crash when hotel is null", () => {
    expect(() =>
      render(<DayStreamCard dayChunk={makeDay({ hotel: null })} />),
    ).not.toThrow();
  });
});

describe("DayStreamCard — transport", () => {
  it("renders transport mode and route", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    expect(screen.getByText(/flight.*mumbai.*goa/i)).toBeInTheDocument();
  });

  it("does NOT crash when transport is null", () => {
    expect(() =>
      render(<DayStreamCard dayChunk={makeDay({ transport: null })} />),
    ).not.toThrow();
  });
});

describe("DayStreamCard — activities", () => {
  it("renders activity titles", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    expect(screen.getByText("Check in to hotel")).toBeInTheDocument();
  });

  it("renders activity time", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    expect(screen.getByText("16:00")).toBeInTheDocument();
  });

  it("handles empty activities array", () => {
    expect(() =>
      render(<DayStreamCard dayChunk={makeDay({ activities: [] })} />),
    ).not.toThrow();
  });
});

describe("DayStreamCard — meals", () => {
  it("renders meal name", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    expect(screen.getByText("The Fish Curry House")).toBeInTheDocument();
  });

  it("renders meal cuisine", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    expect(screen.getByText(/goan/i)).toBeInTheDocument();
  });

  it("handles empty meals array", () => {
    expect(() =>
      render(<DayStreamCard dayChunk={makeDay({ meals: [] })} />),
    ).not.toThrow();
  });
});

describe("DayStreamCard — AI notes", () => {
  it("renders ai_notes when present", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    expect(screen.getByText(/great beach destination/i)).toBeInTheDocument();
  });

  it("does NOT crash when ai_notes is empty", () => {
    expect(() =>
      render(<DayStreamCard dayChunk={makeDay({ ai_notes: "" })} />),
    ).not.toThrow();
  });
});

describe("DayStreamCard — accessibility", () => {
  it("renders as an article element", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    expect(screen.getByRole("article")).toBeInTheDocument();
  });

  it("has unique id based on day number", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    expect(document.getElementById("day-card-1")).toBeInTheDocument();
  });

  it("has aria-labelledby pointing to heading", () => {
    render(<DayStreamCard dayChunk={makeDay()} />);
    const article = screen.getByRole("article");
    expect(article).toHaveAttribute("aria-labelledby", "day-card-heading-1");
  });

  it("renders multiple cards with unique IDs", () => {
    const day2: DayChunk = { ...makeDay(), day: 2, data: { ...makeDay().data, day: 2 } };
    render(
      <>
        <DayStreamCard dayChunk={makeDay()} />
        <DayStreamCard dayChunk={day2} />
      </>,
    );
    expect(document.getElementById("day-card-1")).toBeInTheDocument();
    expect(document.getElementById("day-card-2")).toBeInTheDocument();
  });
});
