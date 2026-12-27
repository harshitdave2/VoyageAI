/**
 * TagSelector component tests.
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TagSelector } from "@/components/travel/TagSelector";

const OPTIONS = ["Food", "History", "Nature", "Photography"];

describe("TagSelector", () => {
  it("renders all options as chips", () => {
    render(<TagSelector options={OPTIONS} value={[]} onChange={vi.fn()} />);
    OPTIONS.forEach((label) => {
      expect(screen.getByText(label)).toBeInTheDocument();
    });
  });

  it("renders label when provided", () => {
    render(<TagSelector label="Interests" options={OPTIONS} value={[]} onChange={vi.fn()} />);
    expect(screen.getByText("Interests")).toBeInTheDocument();
  });

  it("shows selected chips as aria-checked true", () => {
    render(<TagSelector options={OPTIONS} value={["Food"]} onChange={vi.fn()} />);
    const foodChip = screen.getByRole("checkbox", { name: "Food" });
    expect(foodChip).toHaveAttribute("aria-checked", "true");
  });

  it("shows unselected chips as aria-checked false", () => {
    render(<TagSelector options={OPTIONS} value={[]} onChange={vi.fn()} />);
    const chip = screen.getByRole("checkbox", { name: "Food" });
    expect(chip).toHaveAttribute("aria-checked", "false");
  });

  it("calls onChange with new value on chip click (add)", async () => {
    const user = userEvent.setup();
    const onChange = vi.fn();
    render(<TagSelector options={OPTIONS} value={[]} onChange={onChange} />);
    await user.click(screen.getByRole("checkbox", { name: "Food" }));
    expect(onChange).toHaveBeenCalledWith(["Food"]);
  });

  it("calls onChange with removed value on chip click (remove)", async () => {
    const user = userEvent.setup();
    const onChange = vi.fn();
    render(<TagSelector options={OPTIONS} value={["Food", "Nature"]} onChange={onChange} />);
    await user.click(screen.getByRole("checkbox", { name: "Food" }));
    expect(onChange).toHaveBeenCalledWith(["Nature"]);
  });

  it("disables unselected chips when max is reached", () => {
    render(<TagSelector options={OPTIONS} value={["Food", "History"]} max={2} onChange={vi.fn()} />);
    const natureChip = screen.getByRole("checkbox", { name: "Nature" });
    expect(natureChip).toBeDisabled();
  });

  it("does not disable selected chips when max is reached", () => {
    render(<TagSelector options={OPTIONS} value={["Food", "History"]} max={2} onChange={vi.fn()} />);
    expect(screen.getByRole("checkbox", { name: "Food" })).not.toBeDisabled();
  });

  it("shows error message", () => {
    render(<TagSelector options={OPTIONS} value={[]} onChange={vi.fn()} error="Select at least one" />);
    expect(screen.getByRole("alert")).toHaveTextContent("Select at least one");
  });

  it("shows max count display", () => {
    render(<TagSelector options={OPTIONS} value={["Food"]} onChange={vi.fn()} max={3} />);
    expect(screen.getByText("1/3 selected")).toBeInTheDocument();
  });
});
