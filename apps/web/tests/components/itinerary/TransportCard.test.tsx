/**
 * TransportCard.test.tsx
 *
 * Tests:
 *   - Provider name rendered
 *   - Departure and arrival times displayed
 *   - Total cost and per-person cost
 *   - Seat class badge
 *   - AI reason text
 *   - Booking link presence/absence
 *   - Optional label rendered
 *   - Overnight indicator
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { TransportCard } from "@/components/itinerary/TransportCard";
import type { TransportDecision } from "@/lib/types";

const baseTransport: TransportDecision = {
  selected_option: {
    option_id: "opt-1",
    mode: "train",
    provider_name: "Rajdhani Express",
    provider_code: "12301",
    provider_type: "railway",
    origin: "Mumbai CST",
    destination: "New Delhi",
    departure_time: "16:00",
    arrival_time: "08:15",
    duration_minutes: 970,
    is_overnight: true,
    seat_classes: [],
    booking_url: "https://irctc.co.in",
    notes: null,
  },
  selected_seat_class: {
    name: "3A",
    display_name: "Third AC",
    cost_per_person: "1200",
    availability: "high",
  },
  cost_per_person: "1200",
  total_cost: "2400",
  reason: "Best value for 2 travelers with overnight travel saving hotel cost",
  alternatives: [],
};

describe("TransportCard — content", () => {
  it("renders provider name", () => {
    render(<TransportCard transport={baseTransport} />);
    expect(screen.getByText("Rajdhani Express")).toBeInTheDocument();
  });

  it("renders provider code", () => {
    render(<TransportCard transport={baseTransport} />);
    expect(screen.getByText(/12301/)).toBeInTheDocument();
  });

  it("renders departure time", () => {
    render(<TransportCard transport={baseTransport} />);
    expect(screen.getByText("16:00")).toBeInTheDocument();
  });

  it("renders arrival time", () => {
    render(<TransportCard transport={baseTransport} />);
    expect(screen.getByText("08:15")).toBeInTheDocument();
  });

  it("renders origin city", () => {
    render(<TransportCard transport={baseTransport} />);
    expect(screen.getByText("Mumbai CST")).toBeInTheDocument();
  });

  it("renders destination city", () => {
    render(<TransportCard transport={baseTransport} />);
    expect(screen.getByText("New Delhi")).toBeInTheDocument();
  });

  it("renders total cost", () => {
    render(<TransportCard transport={baseTransport} />);
    expect(screen.getByText(/2,400/)).toBeInTheDocument();
  });

  it("renders cost per person", () => {
    render(<TransportCard transport={baseTransport} />);
    expect(screen.getByText(/1,200/)).toBeInTheDocument();
  });
});

describe("TransportCard — seat class and reason", () => {
  it("renders seat class display name", () => {
    render(<TransportCard transport={baseTransport} />);
    expect(screen.getByText("Third AC")).toBeInTheDocument();
  });

  it("renders AI reason", () => {
    render(<TransportCard transport={baseTransport} />);
    expect(screen.getByText(/best value for 2 travelers/i)).toBeInTheDocument();
  });

  it("renders overnight indicator", () => {
    render(<TransportCard transport={baseTransport} />);
    // The overnight badge is a <span> with class rounded-full — use selector to avoid
    // matching the AI reason text which may also mention 'overnight'
    const badge = document.querySelector("span.rounded-full");
    expect(badge?.textContent?.toLowerCase()).toContain("overnight");
  });

  it("does not render overnight indicator when not overnight", () => {
    const opt = { ...baseTransport.selected_option, is_overnight: false };
    // Use a reason without 'overnight' to ensure the badge is truly absent
    const transport = {
      ...baseTransport,
      selected_option: opt,
      reason: "Best value for 2 travelers",
    };
    render(<TransportCard transport={transport} />);
    expect(screen.queryByText(/overnight/i)).not.toBeInTheDocument();
  });
});

describe("TransportCard — label and booking", () => {
  it("renders optional label", () => {
    render(<TransportCard transport={baseTransport} label="Outbound journey" />);
    expect(screen.getByText(/outbound journey/i)).toBeInTheDocument();
  });

  it("renders booking link when present", () => {
    render(<TransportCard transport={baseTransport} />);
    const link = screen.getByRole("link", { name: /book.*ticket/i });
    expect(link).toHaveAttribute("href", "https://irctc.co.in");
  });

  it("does not render booking link when null", () => {
    const opt = { ...baseTransport.selected_option, booking_url: null };
    render(<TransportCard transport={{ ...baseTransport, selected_option: opt }} />);
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
  });
});
