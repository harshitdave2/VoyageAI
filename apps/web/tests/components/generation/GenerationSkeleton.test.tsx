/**
 * GenerationSkeleton.test.tsx
 *
 * Tests:
 *   - Renders without crashing
 *   - Has aria-busy="true"
 *   - Has accessible aria-label
 *   - Contains skeleton elements (shimmer class)
 *   - No visible text content (no premature data)
 *   - Does not throw on render
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { GenerationSkeleton } from "@/components/generation/GenerationSkeleton";

describe("GenerationSkeleton — rendering", () => {
  it("renders without crashing", () => {
    expect(() => render(<GenerationSkeleton />)).not.toThrow();
  });

  it("has aria-busy='true'", () => {
    const { container } = render(<GenerationSkeleton />);
    const skeleton = container.firstChild as HTMLElement;
    expect(skeleton).toHaveAttribute("aria-busy", "true");
  });

  it("has an accessible aria-label", () => {
    render(<GenerationSkeleton />);
    expect(
      screen.getByLabelText(/loading generation interface/i),
    ).toBeInTheDocument();
  });

  it("renders skeleton elements with shimmer class", () => {
    const { container } = render(<GenerationSkeleton />);
    const skeletons = container.querySelectorAll(".skeleton");
    expect(skeletons.length).toBeGreaterThan(0);
  });

  it("renders the waiting message for day cards area", () => {
    render(<GenerationSkeleton />);
    expect(
      screen.getByText(/waiting for ai to generate your itinerary/i),
    ).toBeInTheDocument();
  });
});
