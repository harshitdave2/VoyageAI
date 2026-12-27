import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { ProfileHeader } from "@/components/profile/ProfileHeader";
import type { UserResponse } from "@/lib/types";

// Mock useAuth
vi.mock("@/hooks/useAuth", () => ({
  useAuth: () => ({
    user: null,
  }),
}));

const mockUser: UserResponse = {
  id: "user-123",
  email: "test@example.com",
  full_name: "John Doe",
  avatar_url: null,
  role: "user",
  is_verified: true,
  created_at: "2024-01-15T10:00:00Z",
};

describe("ProfileHeader", () => {
  it("renders user information correctly", () => {
    render(<ProfileHeader user={mockUser} />);

    expect(screen.getByText("John Doe")).toBeInTheDocument();
    expect(screen.getByText("test@example.com")).toBeInTheDocument();
    expect(screen.getByText("Verified")).toBeInTheDocument();
    expect(screen.getByText(/Member since/i)).toBeInTheDocument();
    expect(screen.getByText("J")).toBeInTheDocument(); // Initial
  });

  it("renders custom avatar when avatar_url is provided", () => {
    const userWithAvatar = { ...mockUser, avatar_url: "https://example.com/avatar.jpg" };
    render(<ProfileHeader user={userWithAvatar} />);

    // Next.js <Image> optimizes the src via /_next/image, so we verify
    // the img element is present with the correct alt text instead.
    const img = screen.getByRole("img", { name: "John Doe" });
    expect(img).toBeInTheDocument();
    // The src will contain the encoded URL (Next.js image optimization)
    expect(img.getAttribute("src")).toContain("example.com");
  });
});
