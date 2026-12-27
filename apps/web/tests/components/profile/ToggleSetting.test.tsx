import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { ToggleSetting } from "@/components/profile/ToggleSetting";

describe("ToggleSetting", () => {
  it("renders label, description, and handles switch state", () => {
    const handleChange = vi.fn();

    render(
      <ToggleSetting
        id="test-toggle"
        label="Test Notification"
        description="Receive test alerts"
        checked={false}
        onChange={handleChange}
      />
    );

    expect(screen.getByText("Test Notification")).toBeInTheDocument();
    expect(screen.getByText("Receive test alerts")).toBeInTheDocument();

    const switchBtn = screen.getByRole("switch");
    expect(switchBtn).toHaveAttribute("aria-checked", "false");

    fireEvent.click(switchBtn);
    expect(handleChange).toHaveBeenCalledWith(true);
  });
});
