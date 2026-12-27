import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import DashboardPage from "@/app/(app)/dashboard/page";
import * as hooks from "@/hooks";

// Mock the hooks module
vi.mock("@/hooks", () => ({
  useTrips: vi.fn(),
}));

describe("DashboardPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders loading state initially", () => {
    vi.mocked(hooks.useTrips).mockReturnValue({
      data: undefined,
      isLoading: true,
      page: 1,
      setPage: vi.fn(),
      pageSize: 9,
      setPageSize: vi.fn(),
    } as any);

    render(<DashboardPage />);
    expect(screen.getByLabelText("Loading trips")).toBeInTheDocument();
  });

  it("renders trips correctly", () => {
    vi.mocked(hooks.useTrips).mockReturnValue({
      data: {
        items: [
          {
            id: "trip-1",
            origin_city: "NYC",
            destination_city: "London",
            departure_date: "2024-10-01T00:00:00Z",
            num_days: 5,
            total_budget: "1000",
            currency: "USD",
            num_travelers: 2,
            status: "pending",
            share_token: null,
            created_at: "2024-01-01T00:00:00Z",
          },
        ],
        meta: { total: 1, page: 1, page_size: 9, total_pages: 1 },
      },
      isLoading: false,
      page: 1,
      setPage: vi.fn(),
      pageSize: 9,
      setPageSize: vi.fn(),
    } as any);

    render(<DashboardPage />);
    expect(screen.getByText("London")).toBeInTheDocument();
    expect(screen.getByText("from NYC")).toBeInTheDocument();
  });

  it("renders empty state", () => {
    vi.mocked(hooks.useTrips).mockReturnValue({
      data: {
        items: [],
        meta: { total: 0, page: 1, page_size: 9, total_pages: 0 },
      },
      isLoading: false,
      page: 1,
      setPage: vi.fn(),
      pageSize: 9,
      setPageSize: vi.fn(),
    } as any);

    render(<DashboardPage />);
    expect(screen.getByText("Ready for your next adventure?")).toBeInTheDocument();
  });
});
