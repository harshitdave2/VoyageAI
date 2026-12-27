/**
 * GenerationTimeline.test.tsx
 *
 * Tests:
 *   - Renders all 10 phase steps
 *   - All items pending when currentStep is null
 *   - Correct item marked 'current' based on step message
 *   - Previous items marked 'completed'
 *   - Future items marked 'pending'
 *   - isComplete=true marks all items completed
 *   - Accessible list structure
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { GenerationTimeline } from "@/components/generation/GenerationTimeline";

describe("GenerationTimeline — structure", () => {
  it("renders as an ordered list", () => {
    render(<GenerationTimeline currentStep={null} />);
    expect(screen.getByRole("list")).toBeInTheDocument();
  });

  it("renders 10 list items", () => {
    render(<GenerationTimeline currentStep={null} />);
    const items = screen.getAllByRole("listitem");
    expect(items).toHaveLength(10);
  });

  it("renders all phase labels", () => {
    render(<GenerationTimeline currentStep={null} />);
    expect(screen.getByText("Initialising")).toBeInTheDocument();
    expect(screen.getByText("Allocating Budget")).toBeInTheDocument();
    expect(screen.getByText("Finding Transport")).toBeInTheDocument();
    expect(screen.getByText("Building Constraints")).toBeInTheDocument();
    expect(screen.getByText("Discovering Attractions")).toBeInTheDocument();
    expect(screen.getByText("Discovering Hotels")).toBeInTheDocument();
    expect(screen.getByText("Analysing Trip")).toBeInTheDocument();
    expect(screen.getByText("Creating Strategies")).toBeInTheDocument();
    expect(screen.getByText("Generating Itinerary")).toBeInTheDocument();
    expect(screen.getByText("Saving")).toBeInTheDocument();
  });
});

describe("GenerationTimeline — item states", () => {
  it("marks 'Initialising' as current when step matches", () => {
    render(<GenerationTimeline currentStep="Initialising pipeline..." />);
    const item = screen.getByRole("listitem", { name: /step 1.*initialising.*current/i });
    expect(item).toBeInTheDocument();
  });

  it("marks previous items as completed when mid-stream", () => {
    // Step 5 = Discovering Attractions — items 1-4 should be completed
    render(<GenerationTimeline currentStep="Discovering Attractions nearby" />);
    const initItem = screen.getByRole("listitem", { name: /step 1.*initialising.*completed/i });
    expect(initItem).toBeInTheDocument();
  });

  it("marks future items as pending", () => {
    // Step 1 active — step 10 (Saving) should be pending
    render(<GenerationTimeline currentStep="Initialising the system" />);
    const savingItem = screen.getByRole("listitem", { name: /step 10.*saving.*pending/i });
    expect(savingItem).toBeInTheDocument();
  });

  it("marks all items completed when isComplete=true", () => {
    render(<GenerationTimeline currentStep={null} isComplete={true} />);
    const items = screen.getAllByRole("listitem");
    items.forEach((item) => {
      expect(item).toHaveAttribute("aria-label", expect.stringContaining("completed"));
    });
  });

  it("matches budget step message", () => {
    render(<GenerationTimeline currentStep="Allocating trip budget" />);
    const item = screen.getByRole("listitem", { name: /step 2.*allocating budget.*current/i });
    expect(item).toBeInTheDocument();
  });

  it("matches hotel step message", () => {
    render(<GenerationTimeline currentStep="Finding hotels for accommodation" />);
    const item = screen.getByRole("listitem", { name: /step 6.*discovering hotels.*current/i });
    expect(item).toBeInTheDocument();
  });

  it("all items pending when no step message", () => {
    render(<GenerationTimeline currentStep={null} />);
    const items = screen.getAllByRole("listitem");
    items.forEach((item) => {
      expect(item).toHaveAttribute("aria-label", expect.stringContaining("pending"));
    });
  });
});


describe("GenerationTimeline — section heading", () => {
  it("has a section with accessible heading", () => {
    render(<GenerationTimeline currentStep={null} />);
    expect(screen.getByRole("region", { name: /generation steps/i })).toBeInTheDocument();
  });
});
