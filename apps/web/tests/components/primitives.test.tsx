/**
 * Component foundation tests.
 *
 * Smoke tests for the Phase 9A common UI primitives.
 * These tests verify that each component:
 *   1. Renders without crashing
 *   2. Exposes accessible markup
 *   3. Respects the key props from its interface
 *
 * Phase 9C: Replace with thorough visual regression and interaction tests
 * once the design system is in place.
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { Alert } from "@/components/common/Alert";
import { Spinner } from "@/components/common/Spinner";
import { Input } from "@/components/common/Input";

// ---------------------------------------------------------------------------
// Alert
// ---------------------------------------------------------------------------

describe("Alert", () => {
  it("renders children", () => {
    render(<Alert>Something went wrong</Alert>);
    expect(screen.getByText("Something went wrong")).toBeDefined();
  });

  it("renders with error variant without crashing", () => {
    render(<Alert variant="error">Error</Alert>);
    expect(screen.getByText("Error")).toBeDefined();
  });

  it("renders with success variant without crashing", () => {
    render(<Alert variant="success">Success</Alert>);
    expect(screen.getByText("Success")).toBeDefined();
  });
});

// ---------------------------------------------------------------------------
// Spinner
// ---------------------------------------------------------------------------

describe("Spinner", () => {
  it("renders without crashing", () => {
    const { container } = render(<Spinner />);
    expect(container.firstChild).toBeDefined();
  });
});

// ---------------------------------------------------------------------------
// Input
// ---------------------------------------------------------------------------

describe("Input", () => {
  it("renders without crashing", () => {
    render(<Input id="test-input" />);
    expect(screen.getByRole("textbox")).toBeDefined();
  });

  it("renders a label when provided", () => {
    render(<Input id="email" label="Email address" />);
    expect(screen.getByLabelText("Email address")).toBeDefined();
  });

  it("associates label with input via id", () => {
    render(<Input id="username" label="Username" />);
    const input = screen.getByRole("textbox");
    expect(input.id).toBe("username");
  });

  it("renders error message when error prop is set", () => {
    render(
      <Input id="email" label="Email" error="Please enter a valid email" />,
    );
    expect(screen.getByText("Please enter a valid email")).toBeDefined();
  });

  it("sets aria-invalid when error is provided", () => {
    render(<Input id="email" label="Email" error="Required" />);
    const input = screen.getByRole("textbox");
    expect(input.getAttribute("aria-invalid")).toBe("true");
  });

  it("does not set aria-invalid without error", () => {
    render(<Input id="email" label="Email" />);
    const input = screen.getByRole("textbox");
    expect(input.getAttribute("aria-invalid")).toBe("false");
  });

  it("renders helper text when no error", () => {
    render(
      <Input
        id="email"
        helperText="We will never share your email"
      />,
    );
    expect(screen.getByText("We will never share your email")).toBeDefined();
  });

  it("hides helper text when error is also set", () => {
    render(
      <Input
        id="email"
        helperText="Helper text"
        error="Error message"
      />,
    );
    expect(screen.queryByText("Helper text")).toBeNull();
    expect(screen.getByText("Error message")).toBeDefined();
  });
});
