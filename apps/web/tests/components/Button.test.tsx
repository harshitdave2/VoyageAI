/**
 * Button component tests.
 *
 * Verifies the primitive Button renders correctly across variants,
 * handles user interaction, and communicates disabled state accessibly.
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Button } from "@/components/ui/Button";

describe("Button", () => {
  describe("rendering", () => {
    it("renders children correctly", () => {
      render(<Button>Click me</Button>);
      expect(screen.getByRole("button", { name: "Click me" })).toBeInTheDocument();
    });

    it("applies primary variant by default", () => {
      render(<Button>Primary</Button>);
      const btn = screen.getByRole("button");
      expect(btn.className).toContain("bg-brand-600");
    });

    it("applies secondary variant classes", () => {
      render(<Button variant="secondary">Secondary</Button>);
      const btn = screen.getByRole("button");
      expect(btn.className).toContain("bg-surface-800");
    });

    it("applies danger variant classes", () => {
      render(<Button variant="danger">Delete</Button>);
      const btn = screen.getByRole("button");
      expect(btn.className).toContain("bg-danger-600");
    });

    it("applies ghost variant classes", () => {
      render(<Button variant="ghost">Ghost</Button>);
      const btn = screen.getByRole("button");
      expect(btn.className).toContain("text-slate-400");
    });
  });

  describe("sizes", () => {
    it("applies sm size classes", () => {
      render(<Button size="sm">Small</Button>);
      expect(screen.getByRole("button").className).toContain("h-8");
    });

    it("applies md size by default", () => {
      render(<Button>Medium</Button>);
      expect(screen.getByRole("button").className).toContain("h-10");
    });

    it("applies lg size classes", () => {
      render(<Button size="lg">Large</Button>);
      expect(screen.getByRole("button").className).toContain("h-12");
    });
  });

  describe("interaction", () => {
    it("calls onClick when clicked", async () => {
      const user = userEvent.setup();
      const handleClick = vi.fn();
      render(<Button onClick={handleClick}>Click</Button>);
      await user.click(screen.getByRole("button"));
      expect(handleClick).toHaveBeenCalledOnce();
    });

    it("does not call onClick when disabled", async () => {
      const user = userEvent.setup();
      const handleClick = vi.fn();
      render(<Button disabled onClick={handleClick}>Disabled</Button>);
      await user.click(screen.getByRole("button"));
      expect(handleClick).not.toHaveBeenCalled();
    });
  });

  describe("accessibility", () => {
    it("is disabled via aria when disabled prop is set", () => {
      render(<Button disabled>Disabled</Button>);
      expect(screen.getByRole("button")).toBeDisabled();
    });

    it("merges custom className without breaking base styles", () => {
      render(<Button className="my-custom">Custom</Button>);
      const btn = screen.getByRole("button");
      expect(btn.className).toContain("my-custom");
      expect(btn.className).toContain("bg-brand-600");
    });
  });
});
