import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { TripStatusBadge } from "@/components/trip/TripStatusBadge";

describe("TripStatusBadge", () => {
  it("renders pending status", () => {
    render(<TripStatusBadge status="pending" />);
    expect(screen.getByText("Draft")).toBeInTheDocument();
  });

  it("renders generating status", () => {
    render(<TripStatusBadge status="generating" />);
    expect(screen.getByText("Generating")).toBeInTheDocument();
  });

  it("renders completed status", () => {
    render(<TripStatusBadge status="completed" />);
    expect(screen.getByText("Ready")).toBeInTheDocument();
  });

  it("renders failed status", () => {
    render(<TripStatusBadge status="failed" />);
    expect(screen.getByText("Failed")).toBeInTheDocument();
  });

  it("renders archived status", () => {
    render(<TripStatusBadge status="archived" />);
    expect(screen.getByText("Archived")).toBeInTheDocument();
  });
});
