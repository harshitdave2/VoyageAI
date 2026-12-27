/**
 * GenerationHeader.test.tsx
 *
 * Tests:
 *   - Status badge renders correct label for each state
 *   - Status badge has correct ARIA
 *   - Cancel button is enabled when isActive=true
 *   - Cancel button is disabled when isActive=false
 *   - onCancel is called when button clicked (active)
 *   - Trip title, destination, numDays rendered correctly
 *   - Accessible heading structure
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { GenerationHeader } from "@/components/generation/GenerationHeader";
import type { GenerationState } from "@/hooks/useGeneration";

const defaultProps = {
  tripTitle: "Trip to Goa",
  destination: "Goa",
  numDays: 5,
  state: "streaming" as GenerationState,
  isActive: true,
  onCancel: vi.fn(),
};

describe("GenerationHeader — rendering", () => {
  it("renders the trip title as an h1", () => {
    render(<GenerationHeader {...defaultProps} />);
    const heading = screen.getByRole("heading", { level: 1 });
    expect(heading).toHaveTextContent("Trip to Goa");
  });

  it("renders destination", () => {
    render(<GenerationHeader {...defaultProps} />);
    expect(screen.getByText("Goa")).toBeInTheDocument();
  });

  it("renders numDays", () => {
    render(<GenerationHeader {...defaultProps} />);
    expect(screen.getByText(/5 days/i)).toBeInTheDocument();
  });

  it("renders singular 'day' when numDays=1", () => {
    render(<GenerationHeader {...defaultProps} numDays={1} />);
    expect(screen.getByText(/1 day/i)).toBeInTheDocument();
  });

  it("does not render destination if not provided", () => {
    const { queryByText } = render(
      <GenerationHeader {...defaultProps} destination={undefined} />,
    );
    // Goa should not appear since it was the destination
    expect(queryByText("Goa")).not.toBeInTheDocument();
  });
});

describe("GenerationHeader — status badges", () => {
  const states: [GenerationState, string][] = [
    ["idle",      "Waiting"],
    ["starting",  "Connecting"],
    ["streaming", "Generating"],
    ["completed", "Complete"],
    ["failed",    "Failed"],
    ["cancelled", "Cancelled"],
  ];

  states.forEach(([state, expectedLabel]) => {
    it(`renders "${expectedLabel}" badge for state="${state}"`, () => {
      render(<GenerationHeader {...defaultProps} state={state} isActive={false} />);
      expect(screen.getByRole("status")).toHaveTextContent(expectedLabel);
    });
  });

  it("has aria-live on status badge", () => {
    render(<GenerationHeader {...defaultProps} />);
    expect(screen.getByRole("status")).toHaveAttribute("aria-live", "polite");
  });
});

describe("GenerationHeader — cancel button", () => {
  it("is enabled when isActive=true", () => {
    render(<GenerationHeader {...defaultProps} isActive={true} />);
    const btn = screen.getByRole("button", { name: /cancel/i });
    expect(btn).not.toBeDisabled();
  });

  it("is disabled when isActive=false", () => {
    render(<GenerationHeader {...defaultProps} isActive={false} />);
    const btn = screen.getByRole("button", { name: /cancel/i });
    expect(btn).toBeDisabled();
  });

  it("calls onCancel when clicked (active)", async () => {
    const onCancel = vi.fn();
    const user = userEvent.setup();
    render(<GenerationHeader {...defaultProps} isActive={true} onCancel={onCancel} />);
    await user.click(screen.getByRole("button", { name: /cancel/i }));
    expect(onCancel).toHaveBeenCalledOnce();
  });

  it("does NOT call onCancel when disabled", async () => {
    const onCancel = vi.fn();
    const user = userEvent.setup();
    render(<GenerationHeader {...defaultProps} isActive={false} onCancel={onCancel} />);
    await user.click(screen.getByRole("button", { name: /cancel/i }));
    expect(onCancel).not.toHaveBeenCalled();
  });

  it("has aria-label on cancel button", () => {
    render(<GenerationHeader {...defaultProps} />);
    const btn = screen.getByRole("button", { name: /cancel itinerary generation/i });
    expect(btn).toBeInTheDocument();
  });
});
