import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { PreferenceCard } from "@/components/profile/PreferenceCard";

describe("PreferenceCard", () => {
  it("renders all preference select controls", () => {
    render(<PreferenceCard />);

    expect(screen.getByText("Travel Preferences")).toBeInTheDocument();
    expect(screen.getByLabelText(/Preferred Currency/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Preferred Transport Mode/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Preferred Accommodation Style/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Preferred Dietary Preference/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Preferred Travel Pace/i)).toBeInTheDocument();
  });
});
