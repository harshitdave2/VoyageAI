/**
 * Hook foundation tests.
 *
 * Tests the Phase 9A API surface compatibility with Phase 9H-B implementation.
 * Uses renderHook from @testing-library/react.
 *
 * The service is mocked so these tests remain pure unit tests.
 *
 * useGeneration — verifies:
 *   - Initial state is correct (idle)
 *   - start() transitions state to "starting"
 *   - cancel() transitions state to "cancelled"
 *   - reset() returns to idle
 *   - Exposes required API surface
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { renderHook, act } from "@testing-library/react";

// ---------------------------------------------------------------------------
// Mock the generation stream service before importing the hook
// ---------------------------------------------------------------------------

vi.mock("@/services/generation/generation-stream.service", () => {
  const mockSub = {
    onChunk: vi.fn().mockReturnThis(),
    onDone: vi.fn().mockReturnThis(),
    onError: vi.fn().mockReturnThis(),
    cancel: vi.fn(),
  };

  return {
    generationStreamService: {
      startGeneration: vi.fn().mockResolvedValue(undefined),
      subscribeToStream: vi.fn(() => mockSub),
      cancelGeneration: vi.fn().mockResolvedValue(undefined),
    },
    GenerationStreamService: vi.fn(),
  };
});

import { useGeneration } from "@/hooks/useGeneration";
import { useGenerationStore } from "@/store/generation.store";

// ---------------------------------------------------------------------------
// Reset store before each test
// ---------------------------------------------------------------------------

beforeEach(() => {
  vi.clearAllMocks();
  useGenerationStore.getState().reset();
});

afterEach(() => {
  useGenerationStore.getState().reset();
});

// ---------------------------------------------------------------------------
// useGeneration — initial state
// ---------------------------------------------------------------------------

describe("useGeneration — initial state", () => {
  it("starts in idle state", () => {
    const { result } = renderHook(() => useGeneration("trip-123"));
    expect(result.current.state).toBe("idle");
  });

  it("starts with empty chunks array", () => {
    const { result } = renderHook(() => useGeneration("trip-123"));
    expect(result.current.chunks).toEqual([]);
  });

  it("starts with progress: 0", () => {
    const { result } = renderHook(() => useGeneration("trip-123"));
    expect(result.current.progress).toBe(0);
  });

  it("starts with no itineraryId", () => {
    const { result } = renderHook(() => useGeneration("trip-123"));
    expect(result.current.itineraryId).toBeNull();
  });

  it("starts with no errorMessage", () => {
    const { result } = renderHook(() => useGeneration("trip-123"));
    expect(result.current.errorMessage).toBeNull();
  });
});

describe("useGeneration — start()", () => {
  it("transitions state to starting", () => {
    const { result } = renderHook(() => useGeneration("trip-123"));
    act(() => {
      result.current.start();
    });
    expect(result.current.state).toBe("starting");
  });

  it("resets chunks on start", () => {
    const { result } = renderHook(() => useGeneration("trip-123"));
    // Simulate having some chunks, then restart
    act(() => {
      result.current.start();
    });
    expect(result.current.chunks).toEqual([]);
  });
});

describe("useGeneration — cancel()", () => {
  it("transitions state to cancelled", () => {
    const { result } = renderHook(() => useGeneration("trip-123"));
    act(() => {
      result.current.start();
    });
    act(() => {
      result.current.cancel();
    });
    expect(result.current.state).toBe("cancelled");
  });
});

describe("useGeneration — reset()", () => {
  it("returns state to idle", () => {
    const { result } = renderHook(() => useGeneration("trip-123"));
    act(() => {
      result.current.start();
    });
    act(() => {
      result.current.reset();
    });
    expect(result.current.state).toBe("idle");
  });

  it("clears progress on reset", () => {
    const { result } = renderHook(() => useGeneration("trip-123"));
    act(() => {
      result.current.reset();
    });
    expect(result.current.progress).toBe(0);
  });
});

describe("useGeneration — exposes required API surface", () => {
  it("exposes start function", () => {
    const { result } = renderHook(() => useGeneration("trip-123"));
    expect(typeof result.current.start).toBe("function");
  });

  it("exposes cancel function", () => {
    const { result } = renderHook(() => useGeneration("trip-123"));
    expect(typeof result.current.cancel).toBe("function");
  });

  it("exposes reset function", () => {
    const { result } = renderHook(() => useGeneration("trip-123"));
    expect(typeof result.current.reset).toBe("function");
  });
});
