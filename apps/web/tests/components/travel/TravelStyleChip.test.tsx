/**
 * TravelStyleChip component tests.
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TravelStyleChip } from "@/components/travel/TravelStyleChip";

describe("TravelStyleChip", () => {
  it("renders label text", () => {
    render(<TravelStyleChip label="Adventure" onToggle={vi.fn()} />);
    expect(screen.getByText("Adventure")).toBeInTheDocument();
  });

  it("has role checkbox", () => {
    render(<TravelStyleChip label="Adventure" onToggle={vi.fn()} />);
    expect(screen.getByRole("checkbox")).toBeInTheDocument();
  });

  it("reflects unselected state as aria-checked false", () => {
    render(<TravelStyleChip label="Budget" selected={false} onToggle={vi.fn()} />);
    expect(screen.getByRole("checkbox")).toHaveAttribute("aria-checked", "false");
  });

  it("reflects selected state as aria-checked true", () => {
    render(<TravelStyleChip label="Luxury" selected={true} onToggle={vi.fn()} />);
    expect(screen.getByRole("checkbox")).toHaveAttribute("aria-checked", "true");
  });

  it("calls onToggle with true when unselected and clicked", async () => {
    const user = userEvent.setup();
    const onToggle = vi.fn();
    render(<TravelStyleChip label="Adventure" selected={false} onToggle={onToggle} />);
    await user.click(screen.getByRole("checkbox"));
    expect(onToggle).toHaveBeenCalledWith(true);
  });

  it("calls onToggle with false when selected and clicked", async () => {
    const user = userEvent.setup();
    const onToggle = vi.fn();
    render(<TravelStyleChip label="Adventure" selected={true} onToggle={onToggle} />);
    await user.click(screen.getByRole("checkbox"));
    expect(onToggle).toHaveBeenCalledWith(false);
  });

  it("does not fire onToggle when disabled", async () => {
    const user = userEvent.setup();
    const onToggle = vi.fn();
    render(<TravelStyleChip label="Adventure" disabled onToggle={onToggle} />);
    await user.click(screen.getByRole("checkbox"));
    expect(onToggle).not.toHaveBeenCalled();
  });

  it("renders emoji when provided", () => {
    render(<TravelStyleChip label="Adventure" emoji="🏔️" onToggle={vi.fn()} />);
    expect(screen.getByText("🏔️")).toBeInTheDocument();
  });
});
