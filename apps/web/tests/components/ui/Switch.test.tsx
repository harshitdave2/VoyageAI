/**
 * Switch component tests.
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Switch } from "@/components/ui/Switch";

describe("Switch", () => {
  it("renders with correct role", () => {
    render(<Switch id="test-switch" checked={false} onChange={vi.fn()} />);
    expect(screen.getByRole("switch")).toBeInTheDocument();
  });

  it("reflects checked=false as aria-checked false", () => {
    render(<Switch id="sw" checked={false} onChange={vi.fn()} />);
    expect(screen.getByRole("switch")).toHaveAttribute("aria-checked", "false");
  });

  it("reflects checked=true as aria-checked true", () => {
    render(<Switch id="sw" checked={true} onChange={vi.fn()} />);
    expect(screen.getByRole("switch")).toHaveAttribute("aria-checked", "true");
  });

  it("calls onChange with toggled value when clicked", async () => {
    const user = userEvent.setup();
    const onChange = vi.fn();
    render(<Switch id="sw" checked={false} onChange={onChange} />);
    await user.click(screen.getByRole("switch"));
    expect(onChange).toHaveBeenCalledWith(true);
  });

  it("calls onChange with false when currently checked", async () => {
    const user = userEvent.setup();
    const onChange = vi.fn();
    render(<Switch id="sw" checked={true} onChange={onChange} />);
    await user.click(screen.getByRole("switch"));
    expect(onChange).toHaveBeenCalledWith(false);
  });

  it("renders label when provided", () => {
    render(<Switch id="sw" label="Enable notifications" checked={false} onChange={vi.fn()} />);
    expect(screen.getByText("Enable notifications")).toBeInTheDocument();
  });

  it("does not call onChange when disabled", async () => {
    const user = userEvent.setup();
    const onChange = vi.fn();
    render(<Switch id="sw" checked={false} onChange={onChange} disabled />);
    await user.click(screen.getByRole("switch"));
    expect(onChange).not.toHaveBeenCalled();
  });

  it("renders sm size with smaller track", () => {
    const { container } = render(<Switch id="sw" checked={false} onChange={vi.fn()} size="sm" />);
    expect(container.querySelector("button")?.className).toContain("h-5");
  });
});
