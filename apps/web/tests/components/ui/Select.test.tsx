/**
 * Select component tests.
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Select } from "@/components/ui/Select";

const OPTIONS = [
  { value: "3", label: "3 days" },
  { value: "7", label: "7 days" },
  { value: "14", label: "14 days" },
];

describe("Select", () => {
  it("renders all options", () => {
    render(<Select id="dur" options={OPTIONS} />);
    OPTIONS.forEach(({ label }) => {
      expect(screen.getByRole("option", { name: label })).toBeInTheDocument();
    });
  });

  it("renders label when provided", () => {
    render(<Select id="dur" label="Duration" options={OPTIONS} />);
    expect(screen.getByLabelText("Duration")).toBeInTheDocument();
  });

  it("renders placeholder option", () => {
    render(<Select id="dur" options={OPTIONS} placeholder="Select a duration" />);
    expect(screen.getByRole("option", { name: "Select a duration" })).toBeInTheDocument();
  });

  it("fires onChange when option is selected", async () => {
    const user = userEvent.setup();
    const onChange = vi.fn();
    render(<Select id="dur" options={OPTIONS} onChange={onChange} />);
    await user.selectOptions(screen.getByRole("combobox"), "7");
    expect(onChange).toHaveBeenCalled();
  });

  it("is disabled when disabled prop is set", () => {
    render(<Select id="dur" options={OPTIONS} disabled />);
    expect(screen.getByRole("combobox")).toBeDisabled();
  });

  it("shows error message", () => {
    render(<Select id="dur" options={OPTIONS} error="Required field" />);
    expect(screen.getByRole("alert")).toHaveTextContent("Required field");
  });

  it("shows helper text when no error", () => {
    render(<Select id="dur" options={OPTIONS} helperText="Choose your trip length" />);
    expect(screen.getByText("Choose your trip length")).toBeInTheDocument();
  });

  it("hides helper text when error is present", () => {
    render(<Select id="dur" options={OPTIONS} error="Error" helperText="Helper" />);
    expect(screen.queryByText("Helper")).not.toBeInTheDocument();
  });
});
