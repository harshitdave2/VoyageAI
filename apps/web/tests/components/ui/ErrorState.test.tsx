/**
 * ErrorState, RetryState, NotFoundState component tests.
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ErrorState, RetryState, NotFoundState } from "@/components/ui/ErrorState";

describe("ErrorState", () => {
  it("renders default title", () => {
    render(<ErrorState />);
    expect(screen.getByText("Something went wrong")).toBeInTheDocument();
  });

  it("renders custom title", () => {
    render(<ErrorState title="Network error" />);
    expect(screen.getByRole("heading", { name: "Network error" })).toBeInTheDocument();
  });

  it("renders description when provided", () => {
    render(<ErrorState description="Please check your connection." />);
    expect(screen.getByText("Please check your connection.")).toBeInTheDocument();
  });

  it("has role alert", () => {
    const { container } = render(<ErrorState />);
    expect(container.querySelector("[role='alert']")).toBeInTheDocument();
  });

  it("renders action slot", () => {
    render(<ErrorState action={<button>Retry</button>} />);
    expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument();
  });
});

describe("RetryState", () => {
  it("renders message", () => {
    render(<RetryState message="Failed to load data." />);
    expect(screen.getByText("Failed to load data.")).toBeInTheDocument();
  });

  it("has role alert", () => {
    const { container } = render(<RetryState />);
    expect(container.querySelector("[role='alert']")).toBeInTheDocument();
  });

  it("renders retry button when onRetry is provided", () => {
    render(<RetryState onRetry={vi.fn()} />);
    expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument();
  });

  it("calls onRetry when button is clicked", async () => {
    const user = userEvent.setup();
    const onRetry = vi.fn();
    render(<RetryState onRetry={onRetry} />);
    await user.click(screen.getByRole("button", { name: "Retry" }));
    expect(onRetry).toHaveBeenCalledOnce();
  });

  it("does not render retry button when onRetry is omitted", () => {
    render(<RetryState />);
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });
});

describe("NotFoundState", () => {
  it("renders default title", () => {
    render(<NotFoundState />);
    expect(screen.getByText("Not found")).toBeInTheDocument();
  });

  it("renders custom title and description", () => {
    render(<NotFoundState title="Trip not found" description="It may have been deleted." />);
    expect(screen.getByText("Trip not found")).toBeInTheDocument();
    expect(screen.getByText("It may have been deleted.")).toBeInTheDocument();
  });
});
