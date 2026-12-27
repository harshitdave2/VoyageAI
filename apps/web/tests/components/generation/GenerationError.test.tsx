/**
 * GenerationError.test.tsx
 *
 * Tests:
 *   - Renders error heading
 *   - Renders backend error message
 *   - Renders default message when null
 *   - Retry button calls onRetry
 *   - Back button calls onBack
 *   - role="alert" for immediate announcement
 *   - Proper button IDs for testing
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { GenerationError } from "@/components/generation/GenerationError";

describe("GenerationError — rendering", () => {
  it("renders 'Generation Failed' heading", () => {
    render(
      <GenerationError
        errorMessage="LLM timeout"
        onRetry={vi.fn()}
        onBack={vi.fn()}
      />,
    );
    expect(screen.getByText(/generation failed/i)).toBeInTheDocument();
  });

  it("renders the backend error message", () => {
    render(
      <GenerationError
        errorMessage="The LLM request timed out after 30 seconds."
        onRetry={vi.fn()}
        onBack={vi.fn()}
      />,
    );
    expect(screen.getByText(/llm request timed out/i)).toBeInTheDocument();
  });

  it("renders default message when errorMessage is null", () => {
    render(
      <GenerationError
        errorMessage={null}
        onRetry={vi.fn()}
        onBack={vi.fn()}
      />,
    );
    expect(screen.getByText(/unexpected error/i)).toBeInTheDocument();
  });
});

describe("GenerationError — actions", () => {
  it("retry button calls onRetry", async () => {
    const onRetry = vi.fn();
    const user = userEvent.setup();
    render(
      <GenerationError
        errorMessage="Error"
        onRetry={onRetry}
        onBack={vi.fn()}
      />,
    );
    await user.click(screen.getByRole("button", { name: /try again/i }));
    expect(onRetry).toHaveBeenCalledOnce();
  });

  it("back button calls onBack", async () => {
    const onBack = vi.fn();
    const user = userEvent.setup();
    render(
      <GenerationError
        errorMessage="Error"
        onRetry={vi.fn()}
        onBack={onBack}
      />,
    );
    await user.click(screen.getByRole("button", { name: /back to dashboard/i }));
    expect(onBack).toHaveBeenCalledOnce();
  });
});

describe("GenerationError — accessibility", () => {
  it("has role='alert'", () => {
    render(
      <GenerationError
        errorMessage="Error"
        onRetry={vi.fn()}
        onBack={vi.fn()}
      />,
    );
    expect(screen.getByRole("alert")).toBeInTheDocument();
  });

  it("has aria-live='assertive' for immediate announcement", () => {
    render(
      <GenerationError
        errorMessage="Error"
        onRetry={vi.fn()}
        onBack={vi.fn()}
      />,
    );
    expect(screen.getByRole("alert")).toHaveAttribute("aria-live", "assertive");
  });

  it("retry button has id for test targeting", () => {
    render(
      <GenerationError
        errorMessage="Error"
        onRetry={vi.fn()}
        onBack={vi.fn()}
      />,
    );
    expect(document.getElementById("retry-generation-btn")).toBeInTheDocument();
  });

  it("back button has id for test targeting", () => {
    render(
      <GenerationError
        errorMessage="Error"
        onRetry={vi.fn()}
        onBack={vi.fn()}
      />,
    );
    expect(document.getElementById("back-to-dashboard-btn")).toBeInTheDocument();
  });
});
