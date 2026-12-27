/**
 * BudgetPanel.test.tsx
 *
 * Tests:
 *   - Panel renders with budget label
 *   - Price bucket badge shown
 *   - Total cost vs budget displayed
 *   - Feasible badge shown when is_feasible=true
 *   - Over budget badge shown when is_feasible=false
 *   - Feasibility message rendered when present
 *   - Category progress bars rendered
 *   - Day breakdown toggle shows/hides table
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { BudgetPanel } from "@/components/itinerary/BudgetPanel";
import type { BudgetAllocation } from "@/lib/types";

const baseBudget: BudgetAllocation = {
  total_budget: "25000",
  currency: "INR",
  transport_budget: "5000",
  hotel_per_night: "3000",
  food_per_day: "1000",
  activities_per_day: "500",
  misc_per_day: "200",
  buffer_amount: "2000",
  price_bucket: "mid_range",
  daily_breakdown: [
    { day: 1, transport: "0", hotel: "3000", food: "1000", activities: "500", misc: "200", total: "4700" },
    { day: 2, transport: "5000", hotel: "3000", food: "1000", activities: "500", misc: "200", total: "9700" },
  ],
  is_feasible: true,
  feasibility_message: "Budget is well within range.",
};

describe("BudgetPanel — header", () => {
  it("renders budget breakdown heading", () => {
    render(<BudgetPanel budget={baseBudget} totalCostEstimate="22000" />);
    expect(screen.getByRole("region", { name: /budget breakdown/i })).toBeInTheDocument();
  });

  it("renders price bucket badge", () => {
    render(<BudgetPanel budget={baseBudget} totalCostEstimate="22000" />);
    expect(screen.getByText(/mid-range trip/i)).toBeInTheDocument();
  });
});

describe("BudgetPanel — feasibility", () => {
  it("shows Feasible badge when is_feasible=true", () => {
    render(<BudgetPanel budget={baseBudget} totalCostEstimate="22000" />);
    expect(screen.getByText(/feasible/i)).toBeInTheDocument();
  });

  it("shows Over budget badge when is_feasible=false", () => {
    render(<BudgetPanel budget={{ ...baseBudget, is_feasible: false }} totalCostEstimate="30000" />);
    expect(screen.getByText(/over budget/i)).toBeInTheDocument();
  });

  it("renders feasibility message", () => {
    render(<BudgetPanel budget={baseBudget} totalCostEstimate="22000" />);
    expect(screen.getByText(/budget is well within range/i)).toBeInTheDocument();
  });

  it("does not render feasibility message when null", () => {
    render(<BudgetPanel budget={{ ...baseBudget, feasibility_message: null }} totalCostEstimate="22000" />);
    expect(screen.queryByText(/budget is well within range/i)).not.toBeInTheDocument();
  });
});

describe("BudgetPanel — category bars", () => {
  it("renders Transport progress bar", () => {
    render(<BudgetPanel budget={baseBudget} totalCostEstimate="22000" />);
    expect(screen.getByText("Transport")).toBeInTheDocument();
  });

  it("renders all 5 category labels", () => {
    render(<BudgetPanel budget={baseBudget} totalCostEstimate="22000" />);
    expect(screen.getByText("Transport")).toBeInTheDocument();
    expect(screen.getByText(/hotel/i)).toBeInTheDocument();
    expect(screen.getByText(/food/i)).toBeInTheDocument();
    expect(screen.getByText(/activities/i)).toBeInTheDocument();
    expect(screen.getByText(/buffer/i)).toBeInTheDocument();
  });
});

describe("BudgetPanel — day breakdown toggle", () => {
  it("day breakdown table hidden initially", () => {
    render(<BudgetPanel budget={baseBudget} totalCostEstimate="22000" />);
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });

  it("shows day breakdown table after toggle click", async () => {
    const user = userEvent.setup();
    render(<BudgetPanel budget={baseBudget} totalCostEstimate="22000" />);
    const toggle = screen.getByText(/show day-by-day breakdown/i);
    await user.click(toggle);
    expect(screen.getByRole("table")).toBeInTheDocument();
  });

  it("hides table on second click", async () => {
    const user = userEvent.setup();
    render(<BudgetPanel budget={baseBudget} totalCostEstimate="22000" />);
    const toggle = screen.getByText(/show day-by-day breakdown/i);
    await user.click(toggle);
    await user.click(screen.getByText(/hide day-by-day breakdown/i));
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });

  it("does not render toggle when daily_breakdown is empty", () => {
    render(<BudgetPanel budget={{ ...baseBudget, daily_breakdown: [] }} totalCostEstimate="22000" />);
    expect(screen.queryByText(/day-by-day breakdown/i)).not.toBeInTheDocument();
  });
});
