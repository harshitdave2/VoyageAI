/**
 * HotelCard.test.tsx
 *
 * Tests:
 *   - Name and address rendered
 *   - Star rating renders correct count
 *   - Price and total cost displayed
 *   - Availability badge for all variants
 *   - Tags rendered
 *   - Highlights list rendered
 *   - Booking link only shown when booking_url present
 *   - Guest rating displayed when > 0
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { HotelCard } from "@/components/itinerary/HotelCard";
import type { HotelRecommendation } from "@/lib/types";

const baseHotel: HotelRecommendation = {
  catalogue_id: "hotel-1",
  name: "The Grand Palace",
  address: "MG Road, Bangalore",
  rating: 4.2,
  star_rating: 4,
  price_per_night: "3500",
  total_cost: "10500",
  tags: ["wifi", "pool", "gym"],
  images: [],
  booking_url: "https://booking.example.com/hotel-1",
  highlights: ["Stunning rooftop pool", "24/7 room service"],
  availability: "high",
  scoring: null,
};

describe("HotelCard — content rendering", () => {
  it("renders hotel name", () => {
    render(<HotelCard hotel={baseHotel} />);
    expect(screen.getByText("The Grand Palace")).toBeInTheDocument();
  });

  it("renders hotel address", () => {
    render(<HotelCard hotel={baseHotel} />);
    expect(screen.getByText("MG Road, Bangalore")).toBeInTheDocument();
  });

  it("renders price per night", () => {
    render(<HotelCard hotel={baseHotel} />);
    expect(screen.getByText(/\/night/i)).toBeInTheDocument();
    expect(screen.getByText(/3,500/)).toBeInTheDocument();
  });

  it("renders total cost", () => {
    render(<HotelCard hotel={baseHotel} />);
    expect(screen.getByText(/10,500/)).toBeInTheDocument();
  });

  it("renders star rating with correct aria-label", () => {
    render(<HotelCard hotel={baseHotel} />);
    expect(screen.getByLabelText("4 star hotel")).toBeInTheDocument();
  });

  it("renders guest rating", () => {
    render(<HotelCard hotel={baseHotel} />);
    expect(screen.getByText(/4.2/)).toBeInTheDocument();
  });
});

describe("HotelCard — availability badge", () => {
  it.each([
    ["high",    /high availability/i],
    ["medium",  /medium availability/i],
    ["low",     /low availability/i],
    ["unknown", /availability unknown/i],
  ] as const)("renders '%s' availability correctly", (availability, pattern) => {
    render(<HotelCard hotel={{ ...baseHotel, availability }} />);
    expect(screen.getByText(pattern)).toBeInTheDocument();
  });
});

describe("HotelCard — tags and highlights", () => {
  it("renders all tags", () => {
    render(<HotelCard hotel={baseHotel} />);
    expect(screen.getByText("wifi")).toBeInTheDocument();
    expect(screen.getByText("pool")).toBeInTheDocument();
    expect(screen.getByText("gym")).toBeInTheDocument();
  });

  it("renders highlights as a list", () => {
    render(<HotelCard hotel={baseHotel} />);
    expect(screen.getByText("Stunning rooftop pool")).toBeInTheDocument();
    expect(screen.getByText("24/7 room service")).toBeInTheDocument();
  });

  it("does not render highlights section when empty", () => {
    render(<HotelCard hotel={{ ...baseHotel, highlights: [] }} />);
    expect(screen.queryByText("Stunning rooftop pool")).not.toBeInTheDocument();
  });

  it("does not render tags section when empty", () => {
    const { container } = render(<HotelCard hotel={{ ...baseHotel, tags: [] }} />);
    expect(container.querySelector("[aria-label='Hotel amenities']")).not.toBeInTheDocument();
  });
});

describe("HotelCard — booking link", () => {
  it("renders booking link when booking_url is present", () => {
    render(<HotelCard hotel={baseHotel} />);
    const link = screen.getByRole("link", { name: /book the grand palace/i });
    expect(link).toHaveAttribute("href", "https://booking.example.com/hotel-1");
  });

  it("does not render booking link when booking_url is null", () => {
    render(<HotelCard hotel={{ ...baseHotel, booking_url: null }} />);
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
  });
});

describe("HotelCard — null safety", () => {
  it("renders without star_rating gracefully", () => {
    render(<HotelCard hotel={{ ...baseHotel, star_rating: null }} />);
    expect(screen.getByText("The Grand Palace")).toBeInTheDocument();
    expect(screen.queryByLabelText(/star hotel/)).not.toBeInTheDocument();
  });

  it("renders without guest rating when rating is 0", () => {
    render(<HotelCard hotel={{ ...baseHotel, rating: 0 }} />);
    expect(screen.queryByText(/guest rating/)).not.toBeInTheDocument();
  });
});
