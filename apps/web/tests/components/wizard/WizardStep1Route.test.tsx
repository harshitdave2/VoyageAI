/**
 * tests/components/wizard/WizardStep1Route.test.tsx
 *
 * Tests for the Route step: field rendering, validation, and "Next" behaviour.
 */

import { describe, it, expect, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { act } from "@testing-library/react";
import { WizardStep1Route } from "@/components/wizard/WizardStep1Route";
import { useWizardStore } from "@/store/wizard.store";

beforeEach(() => {
  act(() => {
    useWizardStore.getState().reset();
  });
});

describe("WizardStep1Route", () => {
  it("renders origin and destination inputs", () => {
    render(<WizardStep1Route />);
    expect(screen.getByLabelText(/from/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/to/i)).toBeInTheDocument();
  });

  it("renders the Next button", () => {
    render(<WizardStep1Route />);
    expect(screen.getByRole("button", { name: /continue/i })).toBeInTheDocument();
  });

  it("shows error when both fields are empty on Next click", async () => {
    render(<WizardStep1Route />);
    await userEvent.click(screen.getByRole("button", { name: /continue/i }));
    expect(await screen.findByText(/origin city is required/i)).toBeInTheDocument();
  });

  it("shows error when origin is empty", async () => {
    render(<WizardStep1Route />);
    await userEvent.type(screen.getByLabelText(/to/i), "Goa");
    await userEvent.click(screen.getByRole("button", { name: /continue/i }));
    expect(await screen.findByText(/origin city is required/i)).toBeInTheDocument();
  });

  it("shows error when origin equals destination", async () => {
    render(<WizardStep1Route />);
    await userEvent.type(screen.getByLabelText(/from/i), "Mumbai");
    await userEvent.type(screen.getByLabelText(/to/i), "Mumbai");
    await userEvent.click(screen.getByRole("button", { name: /continue/i }));
    expect(await screen.findByText(/cannot be the same/i)).toBeInTheDocument();
  });

  it("advances the wizard step when both fields are valid", async () => {
    render(<WizardStep1Route />);
    await userEvent.type(screen.getByLabelText(/from/i), "Mumbai");
    await userEvent.type(screen.getByLabelText(/to/i), "Goa");
    await userEvent.click(screen.getByRole("button", { name: /continue/i }));
    expect(useWizardStore.getState().currentStep).toBe(1);
    expect(useWizardStore.getState().completedSteps).toContain(0);
  });

  it("updates store origin_city after blur", async () => {
    render(<WizardStep1Route />);
    const input = screen.getByLabelText(/from/i);
    await userEvent.type(input, "Delhi");
    fireEvent.blur(input);
    expect(useWizardStore.getState().origin_city).toBe("Delhi");
  });

  it("shows popular destination chips", () => {
    render(<WizardStep1Route />);
    expect(screen.getByRole("button", { name: "Goa" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Manali" })).toBeInTheDocument();
  });

  it("clicking a popular destination fills the To field", async () => {
    render(<WizardStep1Route />);
    await userEvent.click(screen.getByRole("button", { name: "Jaipur" }));
    const destinationInput = screen.getByLabelText(/to/i) as HTMLInputElement;
    expect(destinationInput.value).toBe("Jaipur");
  });

  it("renders external fieldErrors", () => {
    render(
      <WizardStep1Route
        fieldErrors={{ origin_city: "Server validation failed" }}
      />
    );
    expect(screen.getByText("Server validation failed")).toBeInTheDocument();
  });
});
