/**
 * Stepper component tests.
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { Stepper, type Step } from "@/components/nav/Stepper";

const STEPS: Step[] = [
  { id: "dest",   label: "Destination", state: "complete" },
  { id: "dates",  label: "Dates",       state: "active" },
  { id: "budget", label: "Budget",      state: "pending" },
  { id: "style",  label: "Style",       state: "error" },
];

describe("Stepper", () => {
  it("renders all step labels", () => {
    render(<Stepper steps={STEPS} />);
    expect(screen.getByText("Destination")).toBeInTheDocument();
    expect(screen.getByText("Dates")).toBeInTheDocument();
    expect(screen.getByText("Budget")).toBeInTheDocument();
    expect(screen.getByText("Style")).toBeInTheDocument();
  });

  it("renders as an ordered list with accessible label", () => {
    render(<Stepper steps={STEPS} />);
    expect(screen.getByRole("list", { name: "Progress steps" })).toBeInTheDocument();
  });

  it("renders numeric label for active step", () => {
    render(<Stepper steps={STEPS} />);
    // "active" step is #2 (index 1)
    expect(screen.getByText("2")).toBeInTheDocument();
  });

  it("renders numeric label for pending step", () => {
    render(<Stepper steps={STEPS} />);
    // "pending" step is #3 (index 2)
    expect(screen.getByText("3")).toBeInTheDocument();
  });

  it("renders 4 steps total", () => {
    render(<Stepper steps={STEPS} />);
    const list = screen.getByRole("list", { name: "Progress steps" });
    expect(list.children).toHaveLength(4);
  });

  it("renders vertical orientation without crashing", () => {
    render(<Stepper steps={STEPS} orientation="vertical" />);
    expect(screen.getByRole("list", { name: "Progress steps" })).toBeInTheDocument();
  });

  it("renders processing state without crashing", () => {
    const processingSteps: Step[] = [
      { id: "a", label: "Loading", state: "processing" },
    ];
    render(<Stepper steps={processingSteps} />);
    expect(screen.getByText("Loading")).toBeInTheDocument();
  });

  it("renders single step", () => {
    render(<Stepper steps={[{ id: "only", label: "Only step", state: "active" }]} />);
    expect(screen.getByText("Only step")).toBeInTheDocument();
  });
});
