/**
 * tests/components/wizard/WizardStep5Preferences.test.tsx
 *
 * Tests for the Preferences step — transport mode validation,
 * dietary conflict detection, and field rendering.
 */

import { describe, it, expect, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { act } from "@testing-library/react";
import { WizardStep5Preferences } from "@/components/wizard/WizardStep5Preferences";
import { useWizardStore } from "@/store/wizard.store";

beforeEach(() => {
  act(() => {
    useWizardStore.getState().reset();
  });
});

describe("WizardStep5Preferences", () => {
  it("renders all transport mode chips", () => {
    render(<WizardStep5Preferences />);
    expect(screen.getByRole("checkbox", { name: /train/i })).toBeInTheDocument();
    expect(screen.getByRole("checkbox", { name: /flight/i })).toBeInTheDocument();
    expect(screen.getByRole("checkbox", { name: /bus/i })).toBeInTheDocument();
    expect(screen.getByRole("checkbox", { name: /car/i })).toBeInTheDocument();
  });

  it("Train is selected by default (from store default)", () => {
    render(<WizardStep5Preferences />);
    expect(
      screen.getByRole("checkbox", { name: /train/i })
    ).toHaveAttribute("aria-checked", "true");
  });

  it("shows error when no transport modes selected on Next click", async () => {
    // Clear transport modes
    act(() => useWizardStore.getState().setTransportModes([]));
    render(<WizardStep5Preferences />);
    await userEvent.click(screen.getByRole("button", { name: /review/i }));
    expect(
      await screen.findByText(/select at least one transport mode/i)
    ).toBeInTheDocument();
  });

  it("advances to step 5 (review) when transport mode is selected", async () => {
    // Must be on step 4 for nextStep() to land on 5
    act(() => useWizardStore.getState().setStep(4));
    // Store defaults have train selected — should pass
    render(<WizardStep5Preferences />);
    await userEvent.click(screen.getByRole("button", { name: /review/i }));
    expect(useWizardStore.getState().currentStep).toBe(5);
    expect(useWizardStore.getState().completedSteps).toContain(4);
  });

  it("renders pace radio group", () => {
    render(<WizardStep5Preferences />);
    // RadioGroup renders a fieldset/legend; the div has role=radiogroup
    // Query by the legend text which is rendered as the label
    expect(screen.getByText(/travel pace/i)).toBeInTheDocument();
    // Inputs are labelled by the full label text (label + description)
    expect(screen.getByRole("radio", { name: /relaxed/i })).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: /moderate/i })).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: /packed/i })).toBeInTheDocument();
  });

  it("moderate pace is pre-selected (default)", () => {
    render(<WizardStep5Preferences />);
    const moderate = screen.getByRole("radio", { name: /moderate/i });
    expect(moderate).toBeChecked();
  });

  it("renders interest tag selector", () => {
    render(<WizardStep5Preferences />);
    expect(screen.getByRole("checkbox", { name: /photography/i })).toBeInTheDocument();
    expect(screen.getByRole("checkbox", { name: /beach/i })).toBeInTheDocument();
  });

  it("shows accessibility notes toggle", () => {
    render(<WizardStep5Preferences />);
    expect(
      screen.getByRole("button", { name: /accessibility or mobility/i })
    ).toBeInTheDocument();
  });

  it("reveals mobility notes textarea when toggle clicked", async () => {
    render(<WizardStep5Preferences />);
    await userEvent.click(
      screen.getByRole("button", { name: /accessibility or mobility/i })
    );
    expect(
      screen.getByPlaceholderText(/wheelchair accessible/i)
    ).toBeInTheDocument();
  });

  it("renders external fieldErrors", () => {
    render(
      <WizardStep5Preferences
        fieldErrors={{ "preferences.transport_modes": "At least one required" }}
      />
    );
    expect(screen.getByText("At least one required")).toBeInTheDocument();
  });
});
