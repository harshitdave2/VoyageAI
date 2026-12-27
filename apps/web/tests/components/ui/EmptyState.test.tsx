/**
 * EmptyState component tests.
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { EmptyState } from "@/components/ui/EmptyState";

describe("EmptyState", () => {
  it("renders title", () => {
    render(<EmptyState title="No trips yet" />);
    expect(screen.getByRole("heading", { name: "No trips yet" })).toBeInTheDocument();
  });

  it("renders description when provided", () => {
    render(<EmptyState title="Empty" description="Start planning your trip." />);
    expect(screen.getByText("Start planning your trip.")).toBeInTheDocument();
  });

  it("does not render description when omitted", () => {
    render(<EmptyState title="Empty" />);
    expect(screen.queryByRole("paragraph")).not.toBeInTheDocument();
  });

  it("renders icon when provided as string", () => {
    render(<EmptyState title="Empty" icon="🗺️" />);
    expect(screen.getByText("🗺️")).toBeInTheDocument();
  });

  it("renders action slot when provided", () => {
    render(<EmptyState title="Empty" action={<button>Plan trip</button>} />);
    expect(screen.getByRole("button", { name: "Plan trip" })).toBeInTheDocument();
  });

  it("applies dashed variant class", () => {
    const { container } = render(<EmptyState title="Empty" variant="dashed" />);
    expect((container.firstChild as HTMLElement).className).toContain("border-dashed");
  });

  it("applies default variant class", () => {
    const { container } = render(<EmptyState title="Empty" variant="default" />);
    expect((container.firstChild as HTMLElement).className).toContain("bg-surface-900");
  });

  it("calls action onClick handler", async () => {
    const user = userEvent.setup();
    const handleClick = vi.fn();
    render(<EmptyState title="Empty" action={<button onClick={handleClick}>Act</button>} />);
    await user.click(screen.getByRole("button", { name: "Act" }));
    expect(handleClick).toHaveBeenCalledOnce();
  });
});
