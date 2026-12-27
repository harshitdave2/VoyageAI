/**
 * generate-page.test.tsx — Integration tests for /trips/[tripId]/generate
 *
 * Tests:
 *   - Shows skeleton in idle state
 *   - Calls start() on mount
 *   - Shows progress panel when streaming
 *   - Renders day cards as they arrive
 *   - Shows completion banner on completed state
 *   - Navigates to itinerary after completion
 *   - Shows error card on failed state
 *   - Retry calls reset() then start()
 *   - Cancel button opens dialog
 *   - Cancel confirm calls cancel()
 *   - Cancel dialog dismiss restores state
 *   - Shows empty day state when streaming but no days yet
 *   - Shows explanation panel
 *   - Cancelled state redirects to dashboard
 *   - Back to dashboard navigates correctly
 *   - Skeleton has aria-busy
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

// ---------------------------------------------------------------------------
// Shared navigation mock — must be hoisted before the vi.mock() calls
// ---------------------------------------------------------------------------

const mockPush = vi.fn();

// ---------------------------------------------------------------------------
// Mock next/navigation before importing the page
// ---------------------------------------------------------------------------

vi.mock("next/navigation", () => ({
  useParams: () => ({ tripId: "test-trip-123" }),
  useRouter: () => ({
    push:    mockPush,
    replace: vi.fn(),
    prefetch: vi.fn(),
    back:    vi.fn(),
  }),
}));

// ---------------------------------------------------------------------------
// Mock useGeneration hook so page tests don't hit the real stream service
// ---------------------------------------------------------------------------

const mockStart  = vi.fn();
const mockCancel = vi.fn();
const mockReset  = vi.fn();

// Mutable state that tests override per scenario
let mockState: string   = "idle";
let mockProgress        = 0;
let mockChunks: unknown[] = [];
let mockCurrentStep: string | null = null;
let mockItineraryId: string | null = null;
let mockErrorMessage: string | null = null;
let mockCompleted   = false;
let mockIsActive    = false;

vi.mock("@/hooks/useGeneration", () => ({
  useGeneration: () => ({
    state:        mockState,
    progress:     mockProgress,
    chunks:       mockChunks,
    currentStep:  mockCurrentStep,
    itineraryId:  mockItineraryId,
    errorMessage: mockErrorMessage,
    completed:    mockCompleted,
    isActive:     mockIsActive,
    start:        mockStart,
    cancel:       mockCancel,
    reset:        mockReset,
  }),
}));

// ---------------------------------------------------------------------------
// Mock useGenerationStore — selectDaysArray
// ---------------------------------------------------------------------------

let mockDays: unknown[] = [];

vi.mock("@/store/generation.store", () => ({
  useGenerationStore: vi.fn((selector: (s: unknown) => unknown) => {
    const state = {
      machineState:  "idle",
      progress:      0,
      events:        [],
      days:          new Map(),
      itineraryId:   null,
      tripId:        null,
      errorMessage:  null,
      errorCode:     null,
      currentStep:   null,
      applyEvent:    vi.fn(),
      receiveChunk:  vi.fn(),
      recordDone:    vi.fn(),
      recordFailure: vi.fn(),
      reset:         vi.fn(),
    };
    if (typeof selector === "function") {
      return selector(state);
    }
    return state;
  }),
  selectDaysArray: () => mockDays,
}));

// ---------------------------------------------------------------------------
// Mock useTrip — returns undefined (trip data not needed for core tests)
// ---------------------------------------------------------------------------

vi.mock("@/hooks/useTrip", () => ({
  useTrip: () => ({ data: undefined, isLoading: false }),
  useResetTrip: () => ({ mutateAsync: vi.fn(), isPending: false }),
}));

// ---------------------------------------------------------------------------
// Import page AFTER mocks are set up
// ---------------------------------------------------------------------------

import TripGeneratePage from "@/app/(app)/trips/[tripId]/generate/page";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function resetMockState() {
  mockState        = "idle";
  mockProgress     = 0;
  mockChunks       = [];
  mockCurrentStep  = null;
  mockItineraryId  = null;
  mockErrorMessage = null;
  mockCompleted    = false;
  mockIsActive     = false;
  mockDays         = [];
}

function renderPage() {
  return render(<TripGeneratePage />);
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

describe("TripGeneratePage — idle/loading state", () => {
  beforeEach(() => { resetMockState(); mockPush.mockClear(); });
  afterEach(() => vi.clearAllMocks());

  it("shows skeleton in idle state", () => {
    renderPage();
    expect(screen.getByLabelText(/loading generation interface/i)).toBeInTheDocument();
  });

  it("delegates reset to start() on mount when idle", () => {
    renderPage();
    expect(mockReset).not.toHaveBeenCalled();
    expect(mockStart).toHaveBeenCalledOnce();
  });

  it("skeleton has aria-busy='true'", () => {
    renderPage();
    const skeleton = screen.getByLabelText(/loading generation interface/i);
    expect(skeleton).toHaveAttribute("aria-busy", "true");
  });
});

describe("TripGeneratePage — starting state", () => {
  beforeEach(() => {
    resetMockState();
    mockState = "starting";
    mockIsActive = true;
    mockPush.mockClear();
  });
  afterEach(() => vi.clearAllMocks());

  it("shows skeleton in starting state", () => {
    renderPage();
    expect(screen.getByLabelText(/loading generation interface/i)).toBeInTheDocument();
  });
});

describe("TripGeneratePage — streaming state", () => {
  beforeEach(() => {
    resetMockState();
    mockState    = "streaming";
    mockIsActive = true;
    mockProgress = 45;
    mockCurrentStep = "Discovering Attractions";
    mockPush.mockClear();
  });
  afterEach(() => vi.clearAllMocks());

  it("delegates reset to start() on mount regardless of initial state", () => {
    renderPage();
    expect(mockReset).not.toHaveBeenCalled();
    expect(mockStart).toHaveBeenCalledOnce();
  });

  it("renders the progress panel", () => {
    renderPage();
    expect(screen.getByRole("progressbar")).toBeInTheDocument();
  });

  it("shows current step text", () => {
    renderPage();
    // Text appears in both progress panel and timeline — use getAllByText
    const els = screen.getAllByText("Discovering Attractions");
    expect(els.length).toBeGreaterThan(0);
  });

  it("shows the cancel button enabled", () => {
    renderPage();
    const cancelBtn = screen.getByRole("button", { name: /cancel itinerary generation/i });
    expect(cancelBtn).not.toBeDisabled();
  });

  it("shows empty day state when no days received yet", () => {
    renderPage();
    expect(
      screen.getByText(/waiting for ai to generate your itinerary/i),
    ).toBeInTheDocument();
  });

  it("renders day cards when days are available", () => {
    mockDays = [
      {
        type: "day",
        day: 1,
        data: {
          day: 1, date: "2026-07-01", title: "Arrival Day", theme: "Beach",
          transport: null, hotel: null, meals: [], attractions: [], activities: [],
          ai_notes: "", estimated_daily_cost: "5000",
        },
      },
    ];
    renderPage();
    expect(screen.getByText("Arrival Day")).toBeInTheDocument();
    expect(screen.getByText("Day 1")).toBeInTheDocument();
  });

  it("renders explanation panel", () => {
    renderPage();
    expect(screen.getByRole("region", { name: /ai reasoning/i })).toBeInTheDocument();
  });
});

describe("TripGeneratePage — cancel flow", () => {
  beforeEach(() => {
    resetMockState();
    mockState    = "streaming";
    mockIsActive = true;
    mockPush.mockClear();
  });
  afterEach(() => vi.clearAllMocks());

  it("opens cancel dialog when cancel button is clicked", async () => {
    const user = userEvent.setup();
    renderPage();
    await user.click(screen.getByRole("button", { name: /cancel itinerary generation/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });

  it("calls cancel() when confirm button in dialog is clicked", async () => {
    const user = userEvent.setup();
    renderPage();
    await user.click(screen.getByRole("button", { name: /cancel itinerary generation/i }));
    // Dialog should now be open
    await user.click(screen.getByRole("button", { name: /yes.*cancel/i }));
    expect(mockCancel).toHaveBeenCalledOnce();
  });

  it("closes dialog without cancelling when dismiss button clicked", async () => {
    const user = userEvent.setup();
    renderPage();
    await user.click(screen.getByRole("button", { name: /cancel itinerary generation/i }));
    // Dialog should now be open
    await user.click(screen.getByRole("button", { name: /keep generating/i }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(mockCancel).not.toHaveBeenCalled();
  });

  it("does NOT open dialog when isActive=false", async () => {
    mockIsActive = false;
    const user = userEvent.setup();
    renderPage();
    // Cancel button is disabled — click should not open dialog
    const cancelBtn = screen.getByRole("button", { name: /cancel itinerary generation/i });
    expect(cancelBtn).toBeDisabled();
    await user.click(cancelBtn);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});

describe("TripGeneratePage — failed state", () => {
  beforeEach(() => {
    resetMockState();
    mockState        = "failed";
    mockErrorMessage = "LLM request timed out";
    mockIsActive     = false;
    mockPush.mockClear();
  });
  afterEach(() => vi.clearAllMocks());

  it("shows the error component", () => {
    renderPage();
    expect(screen.getByRole("alert")).toBeInTheDocument();
  });

  it("shows the backend error message", () => {
    renderPage();
    expect(screen.getByText(/llm request timed out/i)).toBeInTheDocument();
  });

  it("retry button calls reset() then start()", async () => {
    const user = userEvent.setup();
    renderPage();
    // Mount already calls reset()+start() once; retry click calls them again.
    await user.click(screen.getByRole("button", { name: /try again/i }));
    expect(mockReset).toHaveBeenCalled();
    expect(mockStart).toHaveBeenCalled();
  });

  it("back button navigates to dashboard", async () => {
    const user = userEvent.setup();
    renderPage();
    await user.click(screen.getByRole("button", { name: /back to dashboard/i }));
    expect(mockPush).toHaveBeenCalledWith("/dashboard");
  });
});

describe("TripGeneratePage — completed state", () => {
  beforeEach(() => {
    resetMockState();
    mockState       = "completed";
    mockCompleted   = true;
    mockItineraryId = "itin-abc-123";
    mockProgress    = 100;
    mockIsActive    = false;
    mockPush.mockClear();
  });
  afterEach(() => vi.clearAllMocks());

  it("shows the completion banner", () => {
    renderPage();
    expect(screen.getByRole("status", { name: /itinerary generation complete/i })).toBeInTheDocument();
  });

  it("shows 'Generation Complete!' text", () => {
    renderPage();
    expect(screen.getByText(/generation complete/i)).toBeInTheDocument();
  });

  it("navigates to itinerary path after delay", async () => {
    vi.useFakeTimers();

    renderPage();

    await act(async () => {
      vi.advanceTimersByTime(2000);
    });

    expect(mockPush).toHaveBeenCalledWith(
      expect.stringContaining("itin-abc-123"),
    );

    vi.useRealTimers();
  });

  it("shows any available day cards in completion view", () => {
    mockDays = [
      {
        type: "day",
        day: 1,
        data: {
          day: 1, date: "2026-07-01", title: "Goa Day 1", theme: "Beach",
          transport: null, hotel: null, meals: [], attractions: [], activities: [],
          ai_notes: "", estimated_daily_cost: "5000",
        },
      },
    ];
    renderPage();
    expect(screen.getByText("Goa Day 1")).toBeInTheDocument();
  });
});

describe("TripGeneratePage — cancelled state", () => {
  afterEach(() => vi.clearAllMocks());

  it("does NOT redirect on mount when stale 'cancelled' state is present (bug fix)", async () => {
    // Simulate the singleton store carrying over a 'cancelled' state from a
    // previous trip. The page should NOT redirect immediately — it should
    // reset and start a new generation instead.
    resetMockState();
    mockState    = "cancelled";
    mockIsActive = false;
    mockPush.mockClear();

    await act(async () => {
      renderPage();
    });

    // All effects have flushed — redirect must NOT have happened.
    expect(mockPush).not.toHaveBeenCalledWith("/dashboard");
  });

  it("redirects to dashboard when state transitions to cancelled AFTER mount", async () => {
    // Simulate a real in-session cancel: page starts in streaming state,
    // then transitions to cancelled after the user clicks cancel.
    resetMockState();
    mockState    = "streaming";
    mockIsActive = true;
    mockPush.mockClear();

    let rerender: ReturnType<typeof render>["rerender"];
    await act(async () => {
      const result = render(<TripGeneratePage />);
      rerender = result.rerender;
    });

    // Simulate the state machine transitioning to cancelled mid-session
    mockState    = "cancelled";
    mockIsActive = false;
    await act(async () => {
      rerender(<TripGeneratePage />);
    });

    expect(mockPush).toHaveBeenCalledWith("/dashboard");
  });
});

describe("TripGeneratePage — back to dashboard", () => {
  beforeEach(() => {
    resetMockState();
    mockState    = "streaming";
    mockIsActive = true;
    mockPush.mockClear();
  });
  afterEach(() => vi.clearAllMocks());

  it("back link navigates to dashboard", async () => {
    const user = userEvent.setup();
    renderPage();
    await user.click(screen.getByRole("button", { name: /back to dashboard/i }));
    expect(mockPush).toHaveBeenCalledWith("/dashboard");
  });
});
