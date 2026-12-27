/**
 * ActivityCard.test.tsx
 *
 * Tests:
 *   - Name and address rendered
 *   - Duration formatted correctly (sub-hour, hours, mixed)
 *   - Entry fee: "Free entry" when 0, formatted otherwise
 *   - Best time rendered
 *   - Photography score shown / hidden
 *   - No photography warning when not allowed
 *   - Rating rendered
 *   - Tips list rendered
 *   - Opening hours
 *   - Sequence badge shown when sequence prop provided
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ActivityCard } from "@/components/itinerary/ActivityCard";
import type { AttractionRecommendation } from "@/lib/types";

const baseAttraction: AttractionRecommendation = {
  catalogue_id: "attr-1",
  name: "Hampi Ruins",
  address: "Hampi, Karnataka",
  category: "historical",
  entry_fee: "40",
  duration_hours: 3,
  best_time: "morning",
  photography_score: 9,
  photography_allowed: true,
  opening_hours: "6:00 AM – 6:00 PM",
  tips: ["Hire a local guide", "Bring water"],
  images: [],
  rating: 4.8,
  scoring: null,
};

describe("ActivityCard — content", () => {
  it("renders attraction name", () => {
    render(<ActivityCard attraction={baseAttraction} />);
    expect(screen.getByText("Hampi Ruins")).toBeInTheDocument();
  });

  it("renders address", () => {
    render(<ActivityCard attraction={baseAttraction} />);
    expect(screen.getByText(/Hampi, Karnataka/)).toBeInTheDocument();
  });

  it("renders rating", () => {
    render(<ActivityCard attraction={baseAttraction} />);
    expect(screen.getByText("4.8")).toBeInTheDocument();
  });
});

describe("ActivityCard — duration formatting", () => {
  it("renders '3 hours' for duration_hours=3", () => {
    render(<ActivityCard attraction={baseAttraction} />);
    expect(screen.getByText("3 hours")).toBeInTheDocument();
  });

  it("renders '30 min' for duration_hours=0.5", () => {
    render(<ActivityCard attraction={{ ...baseAttraction, duration_hours: 0.5 }} />);
    expect(screen.getByText("30 min")).toBeInTheDocument();
  });

  it("renders '1 hour' for duration_hours=1", () => {
    render(<ActivityCard attraction={{ ...baseAttraction, duration_hours: 1 }} />);
    expect(screen.getByText("1 hour")).toBeInTheDocument();
  });

  it("renders '1h 30m' for duration_hours=1.5", () => {
    render(<ActivityCard attraction={{ ...baseAttraction, duration_hours: 1.5 }} />);
    expect(screen.getByText("1h 30m")).toBeInTheDocument();
  });
});

describe("ActivityCard — entry fee", () => {
  it("renders formatted entry fee", () => {
    render(<ActivityCard attraction={baseAttraction} />);
    expect(screen.getByText(/₹40/)).toBeInTheDocument();
  });

  it("renders 'Free entry' when fee is 0", () => {
    render(<ActivityCard attraction={{ ...baseAttraction, entry_fee: "0" }} />);
    expect(screen.getByText("Free entry")).toBeInTheDocument();
  });
});

describe("ActivityCard — photography", () => {
  it("shows photography score when present and allowed", () => {
    render(<ActivityCard attraction={baseAttraction} />);
    expect(screen.getByText("📸 9/10")).toBeInTheDocument();
  });

  it("hides photography score when null", () => {
    render(<ActivityCard attraction={{ ...baseAttraction, photography_score: null }} />);
    expect(screen.queryByText(/\/10/)).not.toBeInTheDocument();
  });

  it("shows no-photos warning when photography_allowed=false", () => {
    render(<ActivityCard attraction={{ ...baseAttraction, photography_allowed: false }} />);
    expect(screen.getByText(/no photos/i)).toBeInTheDocument();
  });

  it("does not show no-photos warning when photography_allowed=true", () => {
    render(<ActivityCard attraction={baseAttraction} />);
    expect(screen.queryByText(/no photos/i)).not.toBeInTheDocument();
  });
});

describe("ActivityCard — tips and hours", () => {
  it("renders all tips", () => {
    render(<ActivityCard attraction={baseAttraction} />);
    expect(screen.getByText("Hire a local guide")).toBeInTheDocument();
    expect(screen.getByText("Bring water")).toBeInTheDocument();
  });

  it("does not render tips section when empty", () => {
    render(<ActivityCard attraction={{ ...baseAttraction, tips: [] }} />);
    expect(screen.queryByText("Hire a local guide")).not.toBeInTheDocument();
  });

  it("renders opening hours", () => {
    render(<ActivityCard attraction={baseAttraction} />);
    expect(screen.getByText(/6:00 AM/)).toBeInTheDocument();
  });
});

describe("ActivityCard — sequence badge", () => {
  it("renders sequence number when provided", () => {
    render(<ActivityCard attraction={baseAttraction} sequence={3} />);
    expect(screen.getByLabelText("Stop 3")).toBeInTheDocument();
  });

  it("does not render sequence badge when sequence is not provided", () => {
    render(<ActivityCard attraction={baseAttraction} />);
    expect(screen.queryByLabelText(/Stop \d/)).not.toBeInTheDocument();
  });
});
