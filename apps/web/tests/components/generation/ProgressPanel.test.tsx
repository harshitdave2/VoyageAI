/**
 * ProgressPanel.test.tsx
 *
 * Tests:
 *   - Progress bar ARIA attributes
 *   - Percentage display
 *   - Step counter display
 *   - Current step label
 *   - Empty/connecting state
 *   - Complete state styling
 *   - Clamping (> 100 or < 0)
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ProgressPanel } from "@/components/generation/ProgressPanel";

describe("ProgressPanel — progress bar ARIA", () => {
  it("has role='progressbar'", () => {
    render(
      <ProgressPanel progress={50} currentStep="Generating" isActive={true} />,
    );
    expect(screen.getByRole("progressbar")).toBeInTheDocument();
  });

  it("sets aria-valuenow to the progress value", () => {
    render(
      <ProgressPanel progress={68} currentStep="Analysing" isActive={true} />,
    );
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "68");
  });

  it("sets aria-valuemin to 0", () => {
    render(
      <ProgressPanel progress={10} currentStep="Init" isActive={true} />,
    );
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuemin", "0");
  });

  it("sets aria-valuemax to 100", () => {
    render(
      <ProgressPanel progress={10} currentStep="Init" isActive={true} />,
    );
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuemax", "100");
  });
});

describe("ProgressPanel — percentage display", () => {
  it("displays the progress percentage", () => {
    render(
      <ProgressPanel progress={42} currentStep="Building" isActive={true} />,
    );
    expect(screen.getByText("42%")).toBeInTheDocument();
  });

  it("clamps progress to 100 when over", () => {
    render(
      <ProgressPanel progress={150} currentStep="Done" isActive={false} />,
    );
    expect(screen.getByText("100%")).toBeInTheDocument();
  });

  it("clamps progress to 0 when negative", () => {
    render(
      <ProgressPanel progress={-10} currentStep="Starting" isActive={true} />,
    );
    expect(screen.getByText("0%")).toBeInTheDocument();
  });
});

describe("ProgressPanel — step counter", () => {
  it("shows step counter when stepIndex and totalSteps provided", () => {
    render(
      <ProgressPanel
        progress={70}
        currentStep="Generating"
        isActive={true}
        stepIndex={7}
        totalSteps={10}
      />,
    );
    expect(screen.getByText("7 / 10")).toBeInTheDocument();
  });

  it("does not show step counter without stepIndex", () => {
    render(
      <ProgressPanel progress={30} currentStep="Step" isActive={true} />,
    );
    expect(screen.queryByText(/\/ 10/)).not.toBeInTheDocument();
  });
});

describe("ProgressPanel — current step label", () => {
  it("displays currentStep message", () => {
    render(
      <ProgressPanel
        progress={50}
        currentStep="Discovering Attractions"
        isActive={true}
      />,
    );
    expect(screen.getByText("Discovering Attractions")).toBeInTheDocument();
  });

  it("shows connecting placeholder when no step and isActive", () => {
    render(
      <ProgressPanel progress={0} currentStep={null} isActive={true} />,
    );
    expect(screen.getByText(/connecting/i)).toBeInTheDocument();
  });

  it("shows waiting placeholder when not active and no step", () => {
    render(
      <ProgressPanel progress={0} currentStep={null} isActive={false} />,
    );
    expect(screen.getByText(/waiting/i)).toBeInTheDocument();
  });
});

describe("ProgressPanel — complete state", () => {
  it("shows 'Complete' heading when isComplete=true", () => {
    render(
      <ProgressPanel
        progress={100}
        currentStep="Done"
        isActive={false}
        isComplete={true}
      />,
    );
    expect(screen.getByText(/complete/i)).toBeInTheDocument();
  });
});
