import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import ProfilePage from "@/app/(app)/profile/page";
import * as useAuthModule from "@/hooks/useAuth";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false } },
});

function TestWrapper({ children }: { children: React.ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      {children}
    </QueryClientProvider>
  );
}

vi.mock("@/hooks/useAuth", () => ({
  useAuth: vi.fn(),
}));

describe("ProfilePage Integration", () => {
  it("renders profile skeleton when loading", () => {
    vi.mocked(useAuthModule.useAuth).mockReturnValue({
      user: null,
      isAuthenticated: false,
      isLoading: true,
      error: null,
      login: vi.fn(),
      register: vi.fn(),
      logout: vi.fn(),
    });

    render(<ProfilePage />, { wrapper: TestWrapper });
    expect(screen.getByLabelText(/Loading profile/i)).toBeInTheDocument();
  });

  it("renders profile sections when authenticated user exists", () => {
    vi.mocked(useAuthModule.useAuth).mockReturnValue({
      user: {
        id: "user-123",
        email: "test@example.com",
        full_name: "Jane Explorer",
        avatar_url: null,
        role: "user",
        is_verified: true,
        created_at: "2024-01-01T00:00:00Z",
      },
      isAuthenticated: true,
      isLoading: false,
      error: null,
      login: vi.fn(),
      register: vi.fn(),
      logout: vi.fn(),
    });

    render(<ProfilePage />, { wrapper: TestWrapper });
    expect(screen.getByText("Profile & Settings")).toBeInTheDocument();
    expect(screen.getAllByText("Jane Explorer")[0]).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Account" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Preferences" })).toBeInTheDocument();
  });
});
