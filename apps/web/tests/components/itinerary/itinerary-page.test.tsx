/**
 * itinerary-page.test.tsx — Integration tests for /trips/[tripId]/itinerary/[itineraryId]
 *
 * Tests:
 *   - Shows skeleton while loading
 *   - Shows trip error state when useTrip returns an error
 *   - Shows itinerary error state when useItinerary returns an error
 *   - Shows EmptyItinerary when itinerary data is null
 *   - Renders full layout when both trip and itinerary are loaded
 *   - TripHero rendered with destination
 *   - DayCard rendered for each day plan
 *   - ActionBar rendered
 *   - BudgetPanel rendered
 *   - AIInsights rendered
 *   - Regenerate button navigates to /trips/[id]/generate
 *   - Back button navigates to /dashboard
 *   - Print button calls window.print
 *   - Day 1 starts expanded, others collapsed
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

// ---------------------------------------------------------------------------
// Navigation mock — hoisted before module imports
// ---------------------------------------------------------------------------

const mockPush = vi.fn();

vi.mock("next/navigation", () => ({
  useParams: () => ({ tripId: "trip-123", itineraryId: "itin-abc" }),
  useRouter: () => ({
    push:     mockPush,
    replace:  vi.fn(),
    prefetch: vi.fn(),
    back:     vi.fn(),
  }),
}));

// ---------------------------------------------------------------------------
vi.mock("@/services/trip.service", () => ({
  tripService: { createTrip: vi.fn().mockResolvedValue({ trip_id: "copy-123" }) },
}));

// Mock useTrip
// ---------------------------------------------------------------------------

let mockTrip: unknown  = undefined;
let mockTripLoading    = false;
let mockTripError: unknown = null;

vi.mock("@/hooks/useTrip", () => ({
  useTrip: () => ({
    data:      mockTrip,
    isLoading: mockTripLoading,
    error:     mockTripError,
  }),
}));

// ---------------------------------------------------------------------------
// Mock useItinerary
// ---------------------------------------------------------------------------

let mockItinerary: unknown  = undefined;
let mockItinLoading         = false;
let mockItinError: unknown  = null;

vi.mock("@/hooks/useItinerary", () => ({
  useItinerary: () => ({
    data:      mockItinerary,
    isLoading: mockItinLoading,
    error:     mockItinError,
  }),
}));

// ---------------------------------------------------------------------------
// Import page AFTER mocks are established
// ---------------------------------------------------------------------------

import ItineraryPage from "@/app/(app)/trips/[tripId]/itinerary/[itineraryId]/page";
import { ApiError } from "@/lib/api";
import type { TripDetailResponse, ItineraryDetailResponse, DayPlan } from "@/lib/types";

// ---------------------------------------------------------------------------
// Shared fixtures
// ---------------------------------------------------------------------------

const baseTrip: TripDetailResponse = {
  id:               "trip-123",
  origin_city:      "Mumbai",
  destination_city: "Goa",
  departure_date:   "2025-12-01",
  return_date:      "2025-12-05",
  num_days:         5,
  total_budget:     "30000",
  currency:         "INR",
  num_travelers:    2,
  status:           "completed",
  share_token:      null,
  is_public:        false,
  preferences: {
    transport_modes:      ["train"],
    preferred_seat_class: null,
    dietary:              [],
    interests:            [],
    pace:                 "moderate",
    accommodation_style:  "mid_range",
    mobility_notes:       null,
  },
  created_at: "2025-11-01T10:00:00Z",
  updated_at: "2025-11-01T10:00:00Z",
};

const makeDayPlan = (day: number): DayPlan => ({
  day,
  date:                `2025-12-0${day}`,
  title:               `Day ${day} Title`,
  theme:               `Theme ${day}`,
  transport:           null,
  hotel:               null,
  meals:               [],
  attractions:         [],
  activities:          [],
  ai_notes:            `Notes for day ${day}`,
  estimated_daily_cost: "5000",
});

const baseItinerary: ItineraryDetailResponse = {
  itinerary_id:        "itin-abc",
  trip_id:             "trip-123",
  version:             1,
  total_cost_estimate: "27000",
  transport_cost:      "5000",
  accommodation_cost:  "12000",
  food_cost:           "6000",
  activities_cost:     "3000",
  day_plans:           [makeDayPlan(1), makeDayPlan(2), makeDayPlan(3)],
  outbound_transport:  null,
  budget_allocation: {
    total_budget:       "30000",
    currency:           "INR",
    transport_budget:   "5000",
    hotel_per_night:    "4000",
    food_per_day:       "1200",
    activities_per_day: "600",
    misc_per_day:       "200",
    buffer_amount:      "3000",
    price_bucket:       "mid_range",
    daily_breakdown:    [],
    is_feasible:        true,
    feasibility_message: "Budget is achievable.",
  },
  ai_explanation:  "We selected Goa for its beaches and nightlife.",
  generation_meta: {
    model:               "gpt-4o",
    prompt_version:      "v2.1",
    total_tokens:        9000,
    prompt_tokens:       6500,
    completion_tokens:   2500,
    latency_ms:          11000,
    llm_calls:           3,
    cost_usd:            0.045,
  },
  created_at: "2025-11-02T10:00:00Z",
  updated_at: "2025-11-02T10:00:00Z",
} as unknown as ItineraryDetailResponse;

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function resetState() {
  mockTrip         = undefined;
  mockTripLoading  = false;
  mockTripError    = null;
  mockItinerary    = undefined;
  mockItinLoading  = false;
  mockItinError    = null;
}

function renderPage() {
  return render(<ItineraryPage />);
}

// ---------------------------------------------------------------------------
// Loading state
// ---------------------------------------------------------------------------

describe("ItineraryPage — loading state", () => {
  beforeEach(() => { resetState(); mockPush.mockClear(); });
  afterEach(() => vi.clearAllMocks());

  it("renders skeleton when trip is loading", () => {
    mockTripLoading = true;
    renderPage();
    expect(document.querySelector("[aria-busy='true']")).toBeInTheDocument();
  });

  it("renders skeleton when itinerary is loading", () => {
    mockItinLoading = true;
    renderPage();
    expect(document.querySelector("[aria-busy='true']")).toBeInTheDocument();
  });

  it("skeleton announces loading to screen readers", () => {
    mockTripLoading = true;
    renderPage();
    expect(screen.getByLabelText(/loading itinerary/i)).toBeInTheDocument();
  });
});

// ---------------------------------------------------------------------------
// Error states
// ---------------------------------------------------------------------------

describe("ItineraryPage — error states", () => {
  beforeEach(() => { resetState(); mockPush.mockClear(); });
  afterEach(() => vi.clearAllMocks());

  it("shows error state when useTrip returns an error", () => {
    mockTripError = new ApiError("Trip not found", "not_found", 404, null);
    renderPage();
    expect(screen.getByRole("alert")).toBeInTheDocument();
  });

  it("shows error state when useItinerary returns an error", () => {
    mockItinError = new ApiError("Itinerary not found", "not_found", 404, null);
    renderPage();
    expect(screen.getByRole("alert")).toBeInTheDocument();
  });

  it("error state offers Regenerate and Dashboard CTAs", () => {
    mockTripError = new ApiError("not found", "not_found", 404, null);
    renderPage();
    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /generate new itinerary/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /back to dashboard/i })).toBeInTheDocument();
  });
});

// ---------------------------------------------------------------------------
// Empty itinerary state
// ---------------------------------------------------------------------------

describe("ItineraryPage — empty itinerary state", () => {
  beforeEach(() => { resetState(); mockPush.mockClear(); });
  afterEach(() => vi.clearAllMocks());

  it("renders EmptyItinerary when itinerary is null and no error", () => {
    mockTrip      = baseTrip;
    mockItinerary = null;
    renderPage();
    // EmptyItinerary renders a generate CTA
    expect(screen.getByRole("button", { name: /generate.*itinerary/i })).toBeInTheDocument();
  });
});

// ---------------------------------------------------------------------------
// Full loaded state
// ---------------------------------------------------------------------------

describe("ItineraryPage — full loaded layout", () => {
  beforeEach(() => {
    resetState();
    mockPush.mockClear();
    mockTrip      = baseTrip;
    mockItinerary = baseItinerary;
  });
  afterEach(() => vi.clearAllMocks());

  it("renders the destination in h1 (TripHero)", () => {
    renderPage();
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Goa");
  });

  it("renders a DayCard for each day plan", () => {
    renderPage();
    // DayCard articles are rendered with id="day-card-{n}"
    expect(document.querySelector("#day-card-1")).toBeInTheDocument();
    expect(document.querySelector("#day-card-2")).toBeInTheDocument();
    expect(document.querySelector("#day-card-3")).toBeInTheDocument();
  });

  it("renders the ActionBar", () => {
    renderPage();
    expect(
      screen.getByRole("navigation", { name: /itinerary actions/i }),
    ).toBeInTheDocument();
  });

  it("renders the BudgetPanel", () => {
    renderPage();
    expect(
      screen.getByRole("region", { name: /budget breakdown/i }),
    ).toBeInTheDocument();
  });

  it("renders the AIInsights panel", () => {
    renderPage();
    expect(
      screen.getByRole("region", { name: /ai insights/i }),
    ).toBeInTheDocument();
  });

  it("day 1 is expanded by default", () => {
    renderPage();
    // The DayCard for day 1 is opened with defaultExpanded=true
    // We check aria-expanded on the toggle button for day 1
    const toggles = screen.getAllByRole("button");
    // First DayCard button should be expanded
    const dayCardButtons = toggles.filter(
      (b) => b.hasAttribute("aria-expanded"),
    );
    const firstToggle = dayCardButtons[0];
    expect(firstToggle).toHaveAttribute("aria-expanded", "true");
  });

  it("day 2 starts collapsed", () => {
    renderPage();
    const dayCardButtons = screen
      .getAllByRole("button")
      .filter((b) => b.hasAttribute("aria-expanded"));
    const secondToggle = dayCardButtons[1];
    expect(secondToggle).toHaveAttribute("aria-expanded", "false");
  });
});

// ---------------------------------------------------------------------------
// Navigation callbacks
// ---------------------------------------------------------------------------

describe("ItineraryPage — navigation", () => {
  beforeEach(() => {
    resetState();
    mockPush.mockClear();
    mockTrip      = baseTrip;
    mockItinerary = baseItinerary;
  });
  afterEach(() => vi.clearAllMocks());

  it("Regenerate button navigates to /trips/[tripId]/generate", async () => {
    const user = userEvent.setup();
    renderPage();
    // There are two Regenerate buttons (hero + action bar); click the one in the action bar
    const regenerateBtns = screen.getAllByRole("button", { name: /regenerate/i });
    await user.click(regenerateBtns[0]);
    expect(mockPush).toHaveBeenCalledWith(expect.stringContaining("/trips/copy-123/generate"));
  });

  it("Back button in ActionBar navigates to /dashboard", async () => {
    const user = userEvent.setup();
    renderPage();
    // ActionBar back button renders "← Dashboard" text
    await user.click(screen.getByText(/dashboard/i, { selector: "button" }));
    expect(mockPush).toHaveBeenCalledWith("/dashboard");
  });
});

// ---------------------------------------------------------------------------
// Window.print
// ---------------------------------------------------------------------------

describe("ItineraryPage — print action", () => {
  beforeEach(() => {
    resetState();
    mockPush.mockClear();
    mockTrip      = baseTrip;
    mockItinerary = baseItinerary;
    vi.spyOn(window, "print").mockImplementation(() => undefined);
  });
  afterEach(() => vi.clearAllMocks());

  it("Print button calls window.print()", async () => {
    const user = userEvent.setup();
    renderPage();
    await user.click(screen.getByRole("button", { name: /print/i }));
    expect(window.print).toHaveBeenCalledOnce();
  });
});
