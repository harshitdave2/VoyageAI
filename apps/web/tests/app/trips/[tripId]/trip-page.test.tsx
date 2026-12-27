import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import TripOverviewPage from "@/app/(app)/trips/[tripId]/page";
import { useTrip } from "@/hooks/useTrip";

// Mock navigation
vi.mock("next/navigation", () => ({
  useParams: () => ({ tripId: "test-trip-123" }),
  useRouter: () => ({ push: vi.fn() }),
}));

// Mock hooks
vi.mock("@/hooks/useTrip", () => ({
  useTrip: vi.fn(),
  useResetTrip: () => ({ mutateAsync: vi.fn() }),
  useDeleteTrip: vi.fn(() => ({ mutateAsync: vi.fn().mockResolvedValue(undefined) })),
  useCreateTrip: vi.fn(() => ({ mutateAsync: vi.fn().mockResolvedValue({ id: "new-trip-456" }) })),
  tripKeys: {
    lists: () => ["trips", "list"],
    detail: (id: string) => ["trips", id],
    all: ["trips"],
  },
}));

vi.mock("@/hooks/useToast", () => ({
  useToast: () => ({ toast: vi.fn() }),
}));

vi.mock("@tanstack/react-query", () => ({
  useQueryClient: () => ({
    invalidateQueries: vi.fn(),
  }),
}));

// ---------------------------------------------------------------------------
// Shared mock trip fixture
// ---------------------------------------------------------------------------

const mockTripData = {
  id: "test-trip-123",
  origin_city: "New York",
  destination_city: "London",
  departure_date: "2024-05-10",
  return_date: "2024-05-20",
  num_days: 10,
  total_budget: "5000",
  currency: "USD",
  num_travelers: 2,
  status: "pending" as const,
  share_token: null,
  created_at: "2024-01-01T00:00:00Z",
  updated_at: "2024-01-01T00:00:00Z",
  is_public: false,
  preferences: {
    transport_modes: [],
    accommodation_style: "mid_range",
    dietary: [],
    interests: [],
    pace: "moderate",
    preferred_seat_class: null,
    mobility_notes: null,
  },
};

describe("TripOverviewPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders skeleton while loading", () => {
    vi.mocked(useTrip).mockReturnValue({
      data: undefined,
      isLoading: true,
      error: null,
      refetch: vi.fn(),
    } as any);

    const { container } = render(<TripOverviewPage />);
    expect(container.querySelector(".animate-pulse")).toBeInTheDocument();
  });

  it("renders error state when trip fetch fails", () => {
    vi.mocked(useTrip).mockReturnValue({
      data: undefined,
      isLoading: false,
      error: new Error("Failed to load"),
      refetch: vi.fn(),
    } as any);

    render(<TripOverviewPage />);
    expect(screen.getByText(/Something went wrong/i)).toBeInTheDocument();
    expect(screen.getByText(/Failed to load/i)).toBeInTheDocument();
  });

  it("renders error state when data is undefined with no error", () => {
    vi.mocked(useTrip).mockReturnValue({
      data: undefined,
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    } as any);

    render(<TripOverviewPage />);
    expect(screen.getByText(/Something went wrong/i)).toBeInTheDocument();
    expect(screen.getByText(/Trip not found/i)).toBeInTheDocument();
  });

  it("renders the trip overview when data is loaded", () => {
    vi.mocked(useTrip).mockReturnValue({
      data: mockTripData,
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    } as any);

    render(<TripOverviewPage />);
    expect(
      screen.getByRole("heading", { name: /Trip to London/i })
    ).toBeInTheDocument();
    expect(screen.getByText(/Trip Summary/i)).toBeInTheDocument();
    expect(screen.getByText(/Status Timeline/i)).toBeInTheDocument();
    expect(screen.getByText(/Activity History/i)).toBeInTheDocument();
  });

  it("renders action buttons for pending trip status", () => {
    vi.mocked(useTrip).mockReturnValue({
      data: mockTripData,
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    } as any);

    render(<TripOverviewPage />);
    expect(screen.getByRole("button", { name: /Start Generation/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Delete/i })).toBeInTheDocument();
  });
});
