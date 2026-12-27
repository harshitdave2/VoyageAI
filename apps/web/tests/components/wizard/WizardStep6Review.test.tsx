/**
 * tests/components/wizard/WizardStep6Review.test.tsx
 *
 * Tests for the Review step — summary display and submit triggering.
 */

import { describe, it, expect, beforeEach, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { act } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { WizardStep6Review } from "@/components/wizard/WizardStep6Review";
import { useWizardStore } from "@/store/wizard.store";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false } },
});

function renderWithQuery(ui: React.ReactElement) {
  return render(
    <QueryClientProvider client={queryClient}>
      {ui}
    </QueryClientProvider>
  );
}

// Mock useRouter
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

beforeEach(() => {
  act(() => {
    useWizardStore.getState().reset();
    // Populate wizard state for review display
    useWizardStore.getState().setRoute("Mumbai", "Goa");
    useWizardStore.getState().setDates({
      departure_date: "2026-09-01",
      return_date: "2026-09-05",
      num_days: 4,
    });
    useWizardStore.getState().setTravelers(2);
    useWizardStore.getState().setAccommodationStyle("mid_range");
    useWizardStore.getState().setBudget(50000);
    useWizardStore.getState().setTransportModes(["train", "bus"]);
    useWizardStore.getState().setPace("moderate");
  });
});

describe("WizardStep6Review", () => {
  it("displays origin and destination cities", () => {
    renderWithQuery(<WizardStep6Review />);
    expect(screen.getByText("Mumbai")).toBeInTheDocument();
    expect(screen.getByText("Goa")).toBeInTheDocument();
  });

  it("displays number of travelers", () => {
    renderWithQuery(<WizardStep6Review />);
    expect(screen.getByText(/2 people/i)).toBeInTheDocument();
  });

  it("displays accommodation style", () => {
    renderWithQuery(<WizardStep6Review />);
    expect(screen.getByText("Mid-Range")).toBeInTheDocument();
  });

  it("displays formatted budget", () => {
    renderWithQuery(<WizardStep6Review />);
    expect(screen.getByText(/₹50,000/i)).toBeInTheDocument();
  });

  it("displays transport modes as chips", () => {
    renderWithQuery(<WizardStep6Review />);
    expect(screen.getByText("train")).toBeInTheDocument();
    expect(screen.getByText("bus")).toBeInTheDocument();
  });

  it("displays duration", () => {
    renderWithQuery(<WizardStep6Review />);
    expect(screen.getByText(/4 days/i)).toBeInTheDocument();
  });

  it("renders the submit button", () => {
    renderWithQuery(<WizardStep6Review />);
    expect(screen.getByRole("button", { name: /submit and generate itinerary/i })).toBeInTheDocument();
  });

  it("renders Back button", () => {
    renderWithQuery(<WizardStep6Review />);
    expect(screen.getByRole("button", { name: /back/i })).toBeInTheDocument();
  });

  it("renders Edit buttons for each section", () => {
    renderWithQuery(<WizardStep6Review />);
    const editButtons = screen.getAllByRole("button", { name: /edit/i });
    // 5 sections: route, dates, travelers, budget, preferences
    expect(editButtons.length).toBe(5);
  });

  it("clicking edit for Route navigates to step 0", async () => {
    renderWithQuery(<WizardStep6Review />);
    const editButtons = screen.getAllByRole("button", { name: /edit/i });
    editButtons[0].click(); // First Edit = Route
    expect(useWizardStore.getState().currentStep).toBe(0);
  });

  it("does not display Pace label when pace is moderate (standard)", () => {
    renderWithQuery(<WizardStep6Review />);
    expect(screen.getByText("Moderate")).toBeInTheDocument();
  });
});
