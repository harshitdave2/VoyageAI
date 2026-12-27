import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { AccountSection } from "@/components/profile/AccountSection";

const mockLogout = vi.fn();

vi.mock("@/hooks/useAuth", () => ({
  useAuth: () => ({
    user: {
      id: "user-123",
      email: "test@example.com",
      full_name: "John Doe",
      role: "user",
      is_verified: true,
      created_at: "2024-01-15T10:00:00Z",
    },
    logout: mockLogout,
  }),
}));

describe("AccountSection", () => {
  it("renders account details and session controls", () => {
    render(<AccountSection />);

    expect(screen.getByText("Account Details")).toBeInTheDocument();
    expect(screen.getByText("John Doe")).toBeInTheDocument();
    expect(screen.getAllByText("test@example.com")[0]).toBeInTheDocument();
    expect(screen.getByText("Active Session")).toBeInTheDocument();

    const logoutBtn = screen.getByRole("button", { name: /Log Out/i });
    expect(logoutBtn).toBeInTheDocument();

    fireEvent.click(logoutBtn);
    expect(mockLogout).toHaveBeenCalled();
  });
});
