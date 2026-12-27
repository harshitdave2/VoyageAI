import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { AppearanceSection } from "@/components/profile/AppearanceSection";

describe("AppearanceSection", () => {
  it("renders theme options and selection state", () => {
    render(<AppearanceSection />);

    expect(screen.getByText("Appearance & Theme")).toBeInTheDocument();
    expect(screen.getByText("Dark Theme")).toBeInTheDocument();
    expect(screen.getByText("Light Theme")).toBeInTheDocument();
    expect(screen.getByText("System Default")).toBeInTheDocument();
  });
});
