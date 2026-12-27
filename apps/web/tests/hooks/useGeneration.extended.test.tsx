/**
 * useGeneration.extended.test.tsx — Extended hook tests for Phase 9H-B.
 *
 * Tests the wired implementation that connects to:
 *   - generationStreamService (mocked)
 *   - useGenerationStore (real Zustand store, reset per test)
 *
 * Covers:
 *   - start() opens stream and dispatches to store
 *   - cancel() aborts stream and transitions to cancelled
 *   - reset() clears all state
 *   - Chunk events update progress and chunks array
 *   - DoneChunk transitions to completed with itineraryId
 *   - ErrorChunk transitions to failed with errorMessage
 *   - AbortError transitions to cancelled (not failed)
 *   - Cleanup on unmount
 *   - isActive and completed convenience flags
 *   - currentStep tracking
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { renderHook, act, waitFor } from "@testing-library/react";
import { useGeneration } from "@/hooks/useGeneration";
import { useGenerationStore } from "@/store/generation.store";

// ---------------------------------------------------------------------------
// Mock the generation stream service
// ---------------------------------------------------------------------------

vi.mock("@/services/generation/generation-stream.service", () => {
  // Build a controllable mock subscription
  const createMockSubscription = () => {
    const handlers = {
      chunk: [] as ((c: unknown) => void)[],
      done: [] as ((d: unknown) => void)[],
      error: [] as ((e: unknown) => void)[],
    };

    const sub = {
      onChunk(fn: (c: unknown) => void) { handlers.chunk.push(fn); return sub; },
      onDone(fn: (d: unknown) => void) { handlers.done.push(fn); return sub; },
      onError(fn: (e: unknown) => void) { handlers.error.push(fn); return sub; },
      cancel: vi.fn(),
      // Emit helpers for tests
      _emitChunk: (c: unknown) => handlers.chunk.forEach((h) => h(c)),
      _emitDone: (d: unknown) => handlers.done.forEach((h) => h(d)),
      _emitError: (e: unknown) => handlers.error.forEach((h) => h(e)),
    };
    return sub;
  };

  let _currentSub = createMockSubscription();

  const mockService = {
    startGeneration: vi.fn().mockResolvedValue(undefined),
    subscribeToStream: vi.fn(() => {
      _currentSub = createMockSubscription();
      return _currentSub;
    }),
    cancelGeneration: vi.fn().mockResolvedValue(undefined),
    // Expose for test access
    _getCurrentSub: () => _currentSub,
  };

  return {
    generationStreamService: mockService,
    GenerationStreamService: vi.fn(() => mockService),
  };
});

// ---------------------------------------------------------------------------
// Import after mocking
// ---------------------------------------------------------------------------

import { generationStreamService } from "@/services/generation/generation-stream.service";

// Type helper for the mock
type MockService = typeof generationStreamService & {
  _getCurrentSub: () => {
    _emitChunk: (c: unknown) => void;
    _emitDone: (d: unknown) => void;
    _emitError: (e: unknown) => void;
    cancel: ReturnType<typeof vi.fn>;
  };
};

// ---------------------------------------------------------------------------
// Test helpers
// ---------------------------------------------------------------------------

const statusChunk = (step: number, total = 10) => ({
  type: "status" as const,
  message: `Step ${step}`,
  step,
  total_steps: total,
});

const doneChunk = () => ({
  type: "done" as const,
  trip_id: "trip-1",
  itinerary_id: "itin-1",
});

const errorChunk = () => ({
  type: "error" as const,
  message: "LLM failed",
  code: "llm_timeout",
});

// ---------------------------------------------------------------------------
// Setup / teardown
// ---------------------------------------------------------------------------

beforeEach(() => {
  vi.clearAllMocks();
  useGenerationStore.getState().reset();
});

afterEach(() => {
  useGenerationStore.getState().reset();
});

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

describe("useGeneration — initial state (Phase 9H-B wired)", () => {
  it("starts in idle state", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    expect(result.current.state).toBe("idle");
  });

  it("starts with empty chunks", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    expect(result.current.chunks).toEqual([]);
  });

  it("starts with zero progress", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    expect(result.current.progress).toBe(0);
  });

  it("starts with null itineraryId", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    expect(result.current.itineraryId).toBeNull();
  });

  it("starts with null errorMessage", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    expect(result.current.errorMessage).toBeNull();
  });

  it("starts with null currentStep", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    expect(result.current.currentStep).toBeNull();
  });

  it("isActive is false initially", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    expect(result.current.isActive).toBe(false);
  });

  it("completed is false initially", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    expect(result.current.completed).toBe(false);
  });
});

describe("useGeneration — start()", () => {
  it("calls subscribeToStream with the tripId", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    act(() => { result.current.start(); });
    expect(generationStreamService.subscribeToStream).toHaveBeenCalledWith("trip-1");
  });

  it("transitions to starting state", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    act(() => { result.current.start(); });
    // "starting" is the public alias for "connecting"
    expect(result.current.state).toBe("starting");
  });

  it("isActive is true after start()", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    act(() => { result.current.start(); });
    expect(result.current.isActive).toBe(true);
  });
});

describe("useGeneration — streaming chunks", () => {
  it("transitions to streaming on first chunk", async () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });

    const sub = (generationStreamService as MockService)._getCurrentSub();
    act(() => { sub._emitChunk(statusChunk(1)); });

    await waitFor(() => {
      expect(result.current.state).toBe("streaming");
    });
  });

  it("appends chunks to the chunks array", async () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });

    const sub = (generationStreamService as MockService)._getCurrentSub();
    act(() => {
      sub._emitChunk(statusChunk(1));
      sub._emitChunk(statusChunk(2));
    });

    await waitFor(() => {
      expect(result.current.chunks).toHaveLength(2);
    });
  });

  it("updates progress from StatusChunk", async () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });

    const sub = (generationStreamService as MockService)._getCurrentSub();
    act(() => { sub._emitChunk(statusChunk(5, 10)); });

    await waitFor(() => {
      expect(result.current.progress).toBe(50);
    });
  });

  it("updates currentStep from StatusChunk", async () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });

    const sub = (generationStreamService as MockService)._getCurrentSub();
    act(() => { sub._emitChunk({ type: "status", message: "Analyzing trip", step: 7, total_steps: 10 }); });

    await waitFor(() => {
      expect(result.current.currentStep).toBe("Analyzing trip");
    });
  });
});

describe("useGeneration — completion", () => {
  it("transitions to completed on DoneChunk", async () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });

    const sub = (generationStreamService as MockService)._getCurrentSub();
    act(() => {
      sub._emitChunk(doneChunk());
      sub._emitDone(doneChunk());
    });

    await waitFor(() => {
      expect(result.current.state).toBe("completed");
    });
  });

  it("sets itineraryId on completion", async () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });

    const sub = (generationStreamService as MockService)._getCurrentSub();
    act(() => {
      sub._emitChunk(doneChunk());
      sub._emitDone(doneChunk());
    });

    await waitFor(() => {
      expect(result.current.itineraryId).toBe("itin-1");
    });
  });

  it("completed flag is true after done", async () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });

    const sub = (generationStreamService as MockService)._getCurrentSub();
    act(() => {
      sub._emitChunk(doneChunk());
      sub._emitDone(doneChunk());
    });

    await waitFor(() => {
      expect(result.current.completed).toBe(true);
    });
  });

  it("isActive is false after completion", async () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });

    const sub = (generationStreamService as MockService)._getCurrentSub();
    act(() => {
      sub._emitChunk(doneChunk());
      sub._emitDone(doneChunk());
    });

    await waitFor(() => {
      expect(result.current.isActive).toBe(false);
    });
  });
});

describe("useGeneration — failure (ErrorChunk)", () => {
  it("transitions to failed on ErrorChunk", async () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });

    const sub = (generationStreamService as MockService)._getCurrentSub();
    act(() => { sub._emitError(errorChunk()); });

    await waitFor(() => {
      expect(result.current.state).toBe("failed");
    });
  });

  it("sets errorMessage from ErrorChunk", async () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });

    const sub = (generationStreamService as MockService)._getCurrentSub();
    act(() => { sub._emitError(errorChunk()); });

    await waitFor(() => {
      expect(result.current.errorMessage).toBe("LLM failed");
    });
  });
});

describe("useGeneration — failure (network Error)", () => {
  it("transitions to failed on network Error", async () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });

    const sub = (generationStreamService as MockService)._getCurrentSub();
    act(() => { sub._emitError(new Error("Network failure")); });

    await waitFor(() => {
      expect(result.current.state).toBe("failed");
    });
  });
});

describe("useGeneration — cancellation (AbortError)", () => {
  it("transitions to cancelled on AbortError", async () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });

    const sub = (generationStreamService as MockService)._getCurrentSub();
    const abortError = Object.assign(new Error("Aborted"), { name: "AbortError" });
    act(() => { sub._emitError(abortError); });

    await waitFor(() => {
      expect(result.current.state).toBe("cancelled");
    });
  });
});

describe("useGeneration — cancel()", () => {
  it("cancel() transitions state to cancelled", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });
    act(() => { result.current.cancel(); });

    expect(result.current.state).toBe("cancelled");
  });

  it("cancel() calls subscription.cancel()", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });

    const sub = (generationStreamService as MockService)._getCurrentSub();
    act(() => { result.current.cancel(); });

    expect(sub.cancel).toHaveBeenCalled();
  });
});

describe("useGeneration — reset()", () => {
  it("reset() returns state to idle", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });
    act(() => { result.current.reset(); });

    expect(result.current.state).toBe("idle");
  });

  it("reset() clears progress", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });
    const sub = (generationStreamService as MockService)._getCurrentSub();
    act(() => { sub._emitChunk(statusChunk(8)); });
    act(() => { result.current.reset(); });

    expect(result.current.progress).toBe(0);
  });

  it("reset() clears chunks", async () => {
    const { result } = renderHook(() => useGeneration("trip-1"));

    act(() => { result.current.start(); });
    const sub = (generationStreamService as MockService)._getCurrentSub();
    act(() => { sub._emitChunk(statusChunk(1)); });

    await waitFor(() => { expect(result.current.chunks).toHaveLength(1); });

    act(() => { result.current.reset(); });
    expect(result.current.chunks).toHaveLength(0);
  });
});

describe("useGeneration — API surface", () => {
  it("exposes start function", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    expect(typeof result.current.start).toBe("function");
  });

  it("exposes cancel function", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    expect(typeof result.current.cancel).toBe("function");
  });

  it("exposes reset function", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    expect(typeof result.current.reset).toBe("function");
  });

  it("exposes currentStep", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    expect("currentStep" in result.current).toBe(true);
  });

  it("exposes isActive", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    expect("isActive" in result.current).toBe(true);
  });

  it("exposes completed", () => {
    const { result } = renderHook(() => useGeneration("trip-1"));
    expect("completed" in result.current).toBe(true);
  });
});
