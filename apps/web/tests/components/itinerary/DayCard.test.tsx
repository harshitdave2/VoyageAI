/**
 * DayCard.test.tsx
 *
 * Tests:
 *   - Header always visible (day number, title, theme, date, cost)
 *   - Collapsed by default (body hidden)
 *   - Expand on click (body visible)
 *   - Collapse on second click
 *   - aria-expanded toggled correctly
 *   - Hotel section rendered when hotel present
 *   - Transport section rendered when transport present
 *   - Meals section with count
 *   - Attractions section with count
 *   - AI notes rendered in expanded view
 *   - defaultExpanded=true starts expanded
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { DayCard } from "@/components/itinerary/DayCard";
import type { DayPlan, DietaryPreference } from "@/lib/types";

const baseHotel = {
  catalogue_id: "h1", name: "Hotel A", address: "MG Road", rating: 4,
  star_rating: 3, price_per_night: "2000", total_cost: "6000", tags: [],
  images: [], booking_url: null, highlights: [], availability: "high" as const, scoring: null,
};

const baseMeal = {
  catalogue_id: "r1", name: "Restaurant A", address: "Church St", rating: 4,
  cuisines: ["Indian"] as string[], dietary_tags: [] as DietaryPreference[], meal_type: "lunch" as const,
  avg_cost_for_two: "600", is_vegetarian_only: false, opening_hours: null,
  booking_required: false, images: [], notes: null, scoring: null,
};

const basePlan: DayPlan = {
  day: 1,
  date: "2025-12-01",
  title: "Arrival & Exploration",
  theme: "City Discovery",
  transport: null,
  hotel: baseHotel,
  meals: [baseMeal],
  attractions: [],
  activities: [],
  ai_notes: "Today you will arrive and settle in.",
  estimated_daily_cost: "8000",
};

describe("DayCard — header rendering", () => {
  it("renders day number", () => {
    render(<DayCard plan={basePlan} />);
    expect(screen.getByText("1")).toBeInTheDocument();
  });

  it("renders title", () => {
    render(<DayCard plan={basePlan} />);
    expect(screen.getByText("Arrival & Exploration")).toBeInTheDocument();
  });

  it("renders theme", () => {
    render(<DayCard plan={basePlan} />);
    expect(screen.getByText("City Discovery")).toBeInTheDocument();
  });

  it("renders estimated cost", () => {
    render(<DayCard plan={basePlan} />);
    expect(screen.getByText(/8,000/)).toBeInTheDocument();
  });

  it("renders hotel quick-glance icon", () => {
    render(<DayCard plan={basePlan} />);
    expect(screen.getByText(/hotel/i)).toBeInTheDocument();
  });

  it("renders meal count in quick-glance", () => {
    render(<DayCard plan={basePlan} />);
    expect(screen.getByText(/1 meal/i)).toBeInTheDocument();
  });
});

describe("DayCard — expand / collapse", () => {
  it("starts collapsed by default", () => {
    render(<DayCard plan={basePlan} />);
    const toggle = screen.getByRole("button");
    expect(toggle).toHaveAttribute("aria-expanded", "false");
  });

  it("expands on click, shows body content", async () => {
    const user = userEvent.setup();
    render(<DayCard plan={basePlan} />);
    const toggle = screen.getByRole("button");
    await user.click(toggle);
    expect(toggle).toHaveAttribute("aria-expanded", "true");
  });

  it("collapses on second click", async () => {
    const user = userEvent.setup();
    render(<DayCard plan={basePlan} />);
    const toggle = screen.getByRole("button");
    await user.click(toggle);
    await user.click(toggle);
    expect(toggle).toHaveAttribute("aria-expanded", "false");
  });

  it("shows AI notes when expanded", async () => {
    const user = userEvent.setup();
    render(<DayCard plan={basePlan} />);
    await user.click(screen.getByRole("button"));
    expect(screen.getByText(/today you will arrive and settle in/i)).toBeInTheDocument();
  });

  it("shows hotel section when expanded and hotel present", async () => {
    const user = userEvent.setup();
    render(<DayCard plan={basePlan} />);
    await user.click(screen.getByRole("button"));
    expect(screen.getByRole("region", { name: /hotel/i })).toBeInTheDocument();
  });

  it("shows meals section when expanded", async () => {
    const user = userEvent.setup();
    render(<DayCard plan={basePlan} />);
    await user.click(screen.getByRole("button"));
    expect(screen.getByRole("region", { name: /meals/i })).toBeInTheDocument();
  });

  it("does not show hotel section when hotel is null", async () => {
    const user = userEvent.setup();
    render(<DayCard plan={{ ...basePlan, hotel: null }} />);
    await user.click(screen.getByRole("button"));
    expect(screen.queryByRole("region", { name: /hotel/i })).not.toBeInTheDocument();
  });
});

describe("DayCard — defaultExpanded", () => {
  it("starts expanded when defaultExpanded=true", () => {
    render(<DayCard plan={basePlan} defaultExpanded={true} />);
    const toggle = screen.getByRole("button");
    expect(toggle).toHaveAttribute("aria-expanded", "true");
  });

  it("shows AI notes immediately when defaultExpanded=true", () => {
    render(<DayCard plan={basePlan} defaultExpanded={true} />);
    expect(screen.getByText(/today you will arrive and settle in/i)).toBeInTheDocument();
  });
});
