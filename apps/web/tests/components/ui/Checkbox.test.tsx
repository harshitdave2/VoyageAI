/**
 * Checkbox component tests.
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Checkbox } from "@/components/ui/Checkbox";

describe("Checkbox", () => {
  it("renders as a checkbox input", () => {
    render(<Checkbox id="tos" />);
    expect(screen.getByRole("checkbox")).toBeInTheDocument();
  });

  it("renders label when provided", () => {
    render(<Checkbox id="tos" label="I agree to the terms" />);
    expect(screen.getByLabelText("I agree to the terms")).toBeInTheDocument();
  });

  it("is unchecked by default", () => {
    render(<Checkbox id="tos" />);
    expect(screen.getByRole("checkbox")).not.toBeChecked();
  });

  it("reflects checked state", () => {
    render(<Checkbox id="tos" checked onChange={vi.fn()} />);
    expect(screen.getByRole("checkbox")).toBeChecked();
  });

  it("calls onChange when clicked", async () => {
    const user = userEvent.setup();
    const onChange = vi.fn();
    render(<Checkbox id="tos" onChange={onChange} />);
    await user.click(screen.getByRole("checkbox"));
    expect(onChange).toHaveBeenCalled();
  });

  it("does not call onChange when disabled", async () => {
    const user = userEvent.setup();
    const onChange = vi.fn();
    render(<Checkbox id="tos" disabled onChange={onChange} />);
    await user.click(screen.getByRole("checkbox"));
    expect(onChange).not.toHaveBeenCalled();
  });

  it("shows description when provided", () => {
    render(<Checkbox id="tos" label="Accept" description="Read the terms first" />);
    expect(screen.getByText("Read the terms first")).toBeInTheDocument();
  });

  it("is disabled when disabled prop is set", () => {
    render(<Checkbox id="tos" disabled />);
    expect(screen.getByRole("checkbox")).toBeDisabled();
  });
});
