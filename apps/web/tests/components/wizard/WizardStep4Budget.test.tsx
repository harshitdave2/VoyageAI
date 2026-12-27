/**
 * tests/components/wizard/WizardStep4Budget.test.tsx
 *
 * Tests for the Budget step — feasibility floor display and "Next" blocking.
 */

import { describe, it, expect, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { act } from "@testing-library/react";
import { WizardStep4Budget } from "@/components/wizard/WizardStep4Budget";
import { useWizardStore } from "@/store/wizard.store";

beforeEach(() => {
  act(() => {
    useWizardStore.getState().reset();
    // Pre-configure step context: 3 days, 2 travelers
    useWizardStore.getState().setDates({
      departure_date: "2026-09-01",
      return_date: null,
      num_days: 3,
    });
    useWizardStore.getState().setTravelers(2);
  });
});

describe("WizardStep4Budget", () => {
  it("renders the budget selector", () => {
    render(<WizardStep4Budget />);
    expect(screen.getByLabelText(/total trip budget/i)).toBeInTheDocument();
  });

  it("shows minimum budget info for 3 days × 2 travelers", () => {
    render(<WizardStep4Budget />);
    // Min = 500 * 3 * 2 = 3000
    expect(screen.getByText(/₹3,000/i)).toBeInTheDocument();
  });

  it("shows feasibility warning when budget is below minimum", () => {
    act(() => useWizardStore.getState().setBudget(1000)); // Below 3000
    render(<WizardStep4Budget />);
    expect(screen.getByText(/minimum budget not met/i)).toBeInTheDocument();
  });

  it("shows positive feasibility state when budget is above minimum", () => {
    act(() => useWizardStore.getState().setBudget(30000)); // Above 3000
    render(<WizardStep4Budget />);
    expect(screen.getByText(/budget looks good/i)).toBeInTheDocument();
  });

  it("disables Next button when budget is below minimum", () => {
    act(() => useWizardStore.getState().setBudget(500)); // Below floor
    render(<WizardStep4Budget />);
    const nextBtn = screen.getByRole("button", { name: /continue/i });
    expect(nextBtn).toBeDisabled();
  });

  it("enables Next button when budget is above minimum", () => {
    act(() => useWizardStore.getState().setBudget(50000));
    render(<WizardStep4Budget />);
    const nextBtn = screen.getByRole("button", { name: /continue/i });
    expect(nextBtn).not.toBeDisabled();
  });

  it("shows budget breakdown preview when budget is valid", () => {
    act(() => useWizardStore.getState().setBudget(50000));
    render(<WizardStep4Budget />);
    expect(screen.getByText("Transport")).toBeInTheDocument();
    expect(screen.getByText("Hotels")).toBeInTheDocument();
    expect(screen.getByText("Food")).toBeInTheDocument();
    expect(screen.getByText("Activities")).toBeInTheDocument();
  });

  it("shows per-day breakdown", () => {
    act(() => useWizardStore.getState().setBudget(30000));
    render(<WizardStep4Budget />);
    // 30000 / 3 days = 10000/day
    expect(screen.getByText(/₹10,000/i)).toBeInTheDocument();
  });

  it("renders external fieldErrors", () => {
    render(
      <WizardStep4Budget fieldErrors={{ total_budget: "Budget exceeds maximum" }} />
    );
    expect(screen.getByText("Budget exceeds maximum")).toBeInTheDocument();
  });
});
