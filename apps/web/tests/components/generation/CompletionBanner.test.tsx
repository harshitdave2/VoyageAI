/**
 * CompletionBanner.test.tsx
 *
 * Tests:
 *   - Renders success heading
 *   - Shows "Opening your itinerary" message
 *   - Has role="status" for accessibility
 *   - onNavigate called after delayMs
 *   - Countdown decrements
 *   - Cleanup: timers cancelled on unmount
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, act } from "@testing-library/react";
import { CompletionBanner } from "@/components/generation/CompletionBanner";

describe("CompletionBanner — rendering", () => {
  it("renders the completion heading", () => {
    render(<CompletionBanner onNavigate={vi.fn()} />);
    expect(screen.getByText(/generation complete/i)).toBeInTheDocument();
  });

  it("renders the opening message", () => {
    render(<CompletionBanner onNavigate={vi.fn()} />);
    expect(screen.getByText(/opening your itinerary/i)).toBeInTheDocument();
  });

  it("has role='status' for screen reader announcement", () => {
    render(<CompletionBanner onNavigate={vi.fn()} />);
    expect(screen.getByRole("status")).toBeInTheDocument();
  });

  it("has aria-live='assertive'", () => {
    render(<CompletionBanner onNavigate={vi.fn()} />);
    expect(screen.getByRole("status")).toHaveAttribute("aria-live", "assertive");
  });
});

describe("CompletionBanner — navigation timer", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("calls onNavigate after delayMs", () => {
    const onNavigate = vi.fn();
    render(<CompletionBanner onNavigate={onNavigate} delayMs={2000} />);
    expect(onNavigate).not.toHaveBeenCalled();
    act(() => { vi.advanceTimersByTime(2000); });
    expect(onNavigate).toHaveBeenCalledOnce();
  });

  it("does NOT call onNavigate before delayMs", () => {
    const onNavigate = vi.fn();
    render(<CompletionBanner onNavigate={onNavigate} delayMs={2000} />);
    act(() => { vi.advanceTimersByTime(1500); });
    expect(onNavigate).not.toHaveBeenCalled();
  });

  it("shows countdown decrementing", () => {
    render(<CompletionBanner onNavigate={vi.fn()} delayMs={3000} />);
    // Initial: shows 3s
    expect(screen.getByText(/in 3s/i)).toBeInTheDocument();
    act(() => { vi.advanceTimersByTime(1000); });
    expect(screen.getByText(/in 2s/i)).toBeInTheDocument();
  });

  it("cancels timers on unmount (no navigation after unmount)", () => {
    const onNavigate = vi.fn();
    const { unmount } = render(
      <CompletionBanner onNavigate={onNavigate} delayMs={2000} />,
    );
    unmount();
    act(() => { vi.advanceTimersByTime(3000); });
    expect(onNavigate).not.toHaveBeenCalled();
  });

  it("supports custom delayMs", () => {
    const onNavigate = vi.fn();
    render(<CompletionBanner onNavigate={onNavigate} delayMs={500} />);
    act(() => { vi.advanceTimersByTime(500); });
    expect(onNavigate).toHaveBeenCalledOnce();
  });
});
