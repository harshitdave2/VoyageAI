/**
 * ItineraryError.test.tsx
 *
 * Tests:
 *   - Renders as a role="alert" element
 *   - not_found: correct title, description, primary action, secondary action
 *   - forbidden: correct title, no primary action
 *   - network_error: correct title and retry action
 *   - timeout: same config as network_error
 *   - unexpected / null error: fallback title
 *   - Error code displayed when error.code is present
 *   - Primary button calls onPrimary
 *   - Secondary button calls onSecondary
 *   - Primary button hidden when onPrimary not provided
 *   - Secondary button hidden when onSecondary not provided
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ItineraryError } from "@/components/itinerary/ItineraryError";
import { ApiError } from "@/lib/api";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function makeError(code: string, message = "Some error"): ApiError {
  return new ApiError(message, code as ApiError["code"], 400, null);
}

// ---------------------------------------------------------------------------
// Accessibility
// ---------------------------------------------------------------------------

describe("ItineraryError — accessibility", () => {
  it("renders as a role='alert' element", () => {
    render(<ItineraryError error={null} />);
    expect(screen.getByRole("alert")).toBeInTheDocument();
  });
});

// ---------------------------------------------------------------------------
// Error variants
// ---------------------------------------------------------------------------

describe("ItineraryError — not_found variant", () => {
  it("renders 'Itinerary not found' title", () => {
    render(<ItineraryError error={makeError("not_found")} />);
    expect(screen.getByText(/itinerary not found/i)).toBeInTheDocument();
  });

  it("renders a primary CTA when onPrimary provided", () => {
    render(
      <ItineraryError error={makeError("not_found")} onPrimary={vi.fn()} />,
    );
    expect(screen.getByText(/generate new itinerary/i)).toBeInTheDocument();
  });

  it("renders a secondary CTA when onSecondary provided", () => {
    render(
      <ItineraryError error={makeError("not_found")} onSecondary={vi.fn()} />,
    );
    expect(screen.getByText(/back to dashboard/i)).toBeInTheDocument();
  });

  it("hides primary CTA when onPrimary not provided", () => {
    render(<ItineraryError error={makeError("not_found")} />);
    expect(screen.queryByText(/generate new itinerary/i)).not.toBeInTheDocument();
  });

  it("shows error code in small text", () => {
    render(<ItineraryError error={makeError("not_found")} />);
    expect(screen.getByText("not_found")).toBeInTheDocument();
  });
});

describe("ItineraryError — forbidden variant", () => {
  it("renders 'Access denied' title", () => {
    render(<ItineraryError error={makeError("forbidden")} />);
    expect(screen.getByText(/access denied/i)).toBeInTheDocument();
  });

  it("does not render primary CTA for forbidden (no primaryAction defined)", () => {
    render(
      <ItineraryError
        error={makeError("forbidden")}
        onPrimary={vi.fn()}
        onSecondary={vi.fn()}
      />,
    );
    // Primary CTA text is undefined for forbidden, so no primary button.
    expect(screen.queryByText(/generate/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/retry/i)).not.toBeInTheDocument();
  });
});

describe("ItineraryError — network_error variant", () => {
  it("renders 'Connection error' title", () => {
    render(<ItineraryError error={makeError("network_error")} />);
    expect(screen.getByText(/connection error/i)).toBeInTheDocument();
  });

  it("renders Retry as primary CTA", () => {
    render(
      <ItineraryError error={makeError("network_error")} onPrimary={vi.fn()} />,
    );
    expect(screen.getByText(/retry/i)).toBeInTheDocument();
  });
});

describe("ItineraryError — timeout variant", () => {
  it("renders 'Connection error' title for timeout code", () => {
    render(<ItineraryError error={makeError("timeout")} />);
    expect(screen.getByText(/connection error/i)).toBeInTheDocument();
  });
});

describe("ItineraryError — unexpected / null error", () => {
  it("renders 'Something went wrong' for null error", () => {
    render(<ItineraryError error={null} />);
    expect(screen.getByText(/something went wrong/i)).toBeInTheDocument();
  });

  it("renders 'Something went wrong' for unknown error code", () => {
    render(<ItineraryError error={makeError("server_error", "Internal server error")} />);
    expect(screen.getByText(/something went wrong/i)).toBeInTheDocument();
  });

  it("renders the error message from ApiError for unexpected errors", () => {
    render(
      <ItineraryError error={makeError("unknown_code", "Custom error message")} />,
    );
    expect(screen.getByText("Custom error message")).toBeInTheDocument();
  });

  it("does not display error code when error is null", () => {
    render(<ItineraryError error={null} />);
    // The code <p> only renders when error.code is truthy
    expect(screen.queryByText(/error code/i)).not.toBeInTheDocument();
  });
});

// ---------------------------------------------------------------------------
// Button interactions
// ---------------------------------------------------------------------------

describe("ItineraryError — button callbacks", () => {
  it("calls onPrimary when primary button clicked", async () => {
    const user = userEvent.setup();
    const onPrimary = vi.fn();
    render(
      <ItineraryError error={makeError("not_found")} onPrimary={onPrimary} />,
    );
    await user.click(screen.getByRole("button", { name: /generate new itinerary/i }));
    expect(onPrimary).toHaveBeenCalledOnce();
  });

  it("calls onSecondary when secondary button clicked", async () => {
    const user = userEvent.setup();
    const onSecondary = vi.fn();
    render(
      <ItineraryError error={makeError("not_found")} onSecondary={onSecondary} />,
    );
    await user.click(screen.getByRole("button", { name: /back to dashboard/i }));
    expect(onSecondary).toHaveBeenCalledOnce();
  });

  it("hides secondary button when onSecondary not provided", () => {
    render(<ItineraryError error={makeError("not_found")} onPrimary={vi.fn()} />);
    expect(screen.queryByRole("button", { name: /back to dashboard/i })).not.toBeInTheDocument();
  });
});
