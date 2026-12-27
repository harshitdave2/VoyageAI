/**
 * MealCard.test.tsx
 *
 * Tests:
 *   - Name, address rendered
 *   - Meal type label and icon
 *   - Cuisines displayed
 *   - Dietary tags with correct styles
 *   - Avg cost for two
 *   - Pure veg indicator
 *   - Booking required indicator
 *   - Opening hours
 *   - AI notes
 *   - Rating display
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { MealCard } from "@/components/itinerary/MealCard";
import type { RestaurantRecommendation } from "@/lib/types";

const baseRestaurant: RestaurantRecommendation = {
  catalogue_id: "rest-1",
  name: "Karavalli",
  address: "Gateway Hotel, Residency Road",
  rating: 4.6,
  cuisines: ["South Indian", "Coastal"],
  dietary_tags: ["vegetarian", "vegan"],
  meal_type: "dinner",
  avg_cost_for_two: "1800",
  is_vegetarian_only: true,
  opening_hours: "12:00 PM – 11:00 PM",
  booking_required: true,
  images: [],
  notes: "Try the Kerala fish curry",
  scoring: null,
};

describe("MealCard — content", () => {
  it("renders restaurant name", () => {
    render(<MealCard restaurant={baseRestaurant} />);
    expect(screen.getByText("Karavalli")).toBeInTheDocument();
  });

  it("renders address", () => {
    render(<MealCard restaurant={baseRestaurant} />);
    expect(screen.getByText(/Gateway Hotel/i)).toBeInTheDocument();
  });

  it("renders meal type label", () => {
    render(<MealCard restaurant={baseRestaurant} />);
    expect(screen.getByText(/dinner/i)).toBeInTheDocument();
  });

  it("renders cost for two", () => {
    render(<MealCard restaurant={baseRestaurant} />);
    expect(screen.getByText(/1,800/)).toBeInTheDocument();
    expect(screen.getByText(/for 2/i)).toBeInTheDocument();
  });

  it("renders rating", () => {
    render(<MealCard restaurant={baseRestaurant} />);
    expect(screen.getByText("4.6")).toBeInTheDocument();
  });
});

describe("MealCard — cuisines and dietary tags", () => {
  it("renders all cuisines", () => {
    render(<MealCard restaurant={baseRestaurant} />);
    expect(screen.getByText("South Indian")).toBeInTheDocument();
    expect(screen.getByText("Coastal")).toBeInTheDocument();
  });

  it("renders dietary tags list", () => {
    render(<MealCard restaurant={baseRestaurant} />);
    const list = screen.getByRole("list", { name: /dietary options/i });
    expect(list).toBeInTheDocument();
    expect(list.children.length).toBe(2);
  });
});

describe("MealCard — meta indicators", () => {
  it("shows pure veg indicator when is_vegetarian_only=true", () => {
    render(<MealCard restaurant={baseRestaurant} />);
    expect(screen.getByText(/pure veg/i)).toBeInTheDocument();
  });

  it("does not show pure veg when is_vegetarian_only=false", () => {
    render(<MealCard restaurant={{ ...baseRestaurant, is_vegetarian_only: false }} />);
    expect(screen.queryByText(/pure veg/i)).not.toBeInTheDocument();
  });

  it("shows booking required when true", () => {
    render(<MealCard restaurant={baseRestaurant} />);
    expect(screen.getByText(/reservation required/i)).toBeInTheDocument();
  });

  it("does not show booking required when false", () => {
    render(<MealCard restaurant={{ ...baseRestaurant, booking_required: false }} />);
    expect(screen.queryByText(/reservation required/i)).not.toBeInTheDocument();
  });

  it("shows opening hours", () => {
    render(<MealCard restaurant={baseRestaurant} />);
    expect(screen.getByText(/12:00 PM/)).toBeInTheDocument();
  });
});

describe("MealCard — notes", () => {
  it("renders AI notes", () => {
    render(<MealCard restaurant={baseRestaurant} />);
    expect(screen.getByText(/Try the Kerala fish curry/)).toBeInTheDocument();
  });

  it("does not render notes section when notes is null", () => {
    render(<MealCard restaurant={{ ...baseRestaurant, notes: null }} />);
    expect(screen.queryByText(/Try the Kerala fish curry/)).not.toBeInTheDocument();
  });
});

describe("MealCard — rating edge cases", () => {
  it("does not render rating when rating is 0", () => {
    render(<MealCard restaurant={{ ...baseRestaurant, rating: 0 }} />);
    expect(screen.queryByText("0.0")).not.toBeInTheDocument();
  });
});
