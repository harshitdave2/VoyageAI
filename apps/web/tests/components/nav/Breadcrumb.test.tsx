/**
 * Breadcrumb component tests.
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { Breadcrumb } from "@/components/nav/Breadcrumb";

const ITEMS = [
  { label: "Dashboard", href: "/dashboard" },
  { label: "My Trips",  href: "/trips" },
  { label: "Goa Trip" },
];

describe("Breadcrumb", () => {
  it("renders a nav element with accessible label", () => {
    render(<Breadcrumb items={ITEMS} />);
    expect(screen.getByRole("navigation", { name: "Breadcrumb" })).toBeInTheDocument();
  });

  it("renders all breadcrumb labels", () => {
    render(<Breadcrumb items={ITEMS} />);
    expect(screen.getByText("Dashboard")).toBeInTheDocument();
    expect(screen.getByText("My Trips")).toBeInTheDocument();
    expect(screen.getByText("Goa Trip")).toBeInTheDocument();
  });

  it("renders links for non-last items", () => {
    render(<Breadcrumb items={ITEMS} />);
    expect(screen.getByRole("link", { name: "Dashboard" })).toHaveAttribute("href", "/dashboard");
    expect(screen.getByRole("link", { name: "My Trips" })).toHaveAttribute("href", "/trips");
  });

  it("does not render a link for the last (current) item", () => {
    render(<Breadcrumb items={ITEMS} />);
    expect(screen.queryByRole("link", { name: "Goa Trip" })).not.toBeInTheDocument();
  });

  it("marks the last item with aria-current=page", () => {
    render(<Breadcrumb items={ITEMS} />);
    const current = screen.getByText("Goa Trip");
    expect(current).toHaveAttribute("aria-current", "page");
  });

  it("renders a single item with no links", () => {
    render(<Breadcrumb items={[{ label: "Home" }]} />);
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
    expect(screen.getByText("Home")).toHaveAttribute("aria-current", "page");
  });
});
