/**
 * ItinerarySkeleton.test.tsx
 *
 * Tests:
 *   - Renders without crashing
 *   - aria-busy="true" present
 *   - aria-label announces loading
 *   - Skeleton elements present (hero, stats, sidebar, cards)
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ItinerarySkeleton } from "@/components/itinerary/ItinerarySkeleton";

describe("ItinerarySkeleton", () => {
  it("renders without crashing", () => {
    render(<ItinerarySkeleton />);
  });

  it("sets aria-busy='true'", () => {
    render(<ItinerarySkeleton />);
    // The skeleton root div has aria-busy; find it with querySelector since it's a div, not a region
    const busyEl = document.querySelector("[aria-busy='true']");
    expect(busyEl).toBeInTheDocument();
  });

  it("announces loading to screen readers", () => {
    render(<ItinerarySkeleton />);
    expect(screen.getByLabelText(/loading itinerary/i)).toBeInTheDocument();
  });

  it("renders skeleton elements", () => {
    const { container } = render(<ItinerarySkeleton />);
    const skeletons = container.querySelectorAll(".skeleton");
    expect(skeletons.length).toBeGreaterThan(5);
  });
});
