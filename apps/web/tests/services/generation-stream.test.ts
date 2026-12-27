/**
 * generation-stream.test.ts — Comprehensive tests for Phase 9H-B.
 *
 * Covers:
 *   1. SSEParser — all event types, partial chunks, malformed JSON,
 *      unknown fields, multi-line data, empty events, id/retry fields
 *   2. State Machine — all transitions, illegal transitions, terminal/active checks
 *   3. GenerationStreamService — abort, HTTP errors, chunk dispatch,
 *      successful stream, error stream, timeout, cleanup
 *   4. Generation Store — state transitions, chunk recording, day tracking,
 *      completion, failure, reset
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { SSEParser, createSSEParser } from "@/services/generation/sse-parser";
import {
  transition,
  canTransition,
  isTerminal,
  isActive,
  INITIAL_MACHINE_STATE,
  type GenerationMachineState,
  type GenerationEvent,
} from "@/services/generation/state-machine";
import { GenerationStreamService } from "@/services/generation/generation-stream.service";

// ---------------------------------------------------------------------------
// ── SSEParser Tests ─────────────────────────────────────────────────────────
// ---------------------------------------------------------------------------

describe("SSEParser — basic event parsing", () => {
  it("parses a valid status chunk", () => {
    const parser = new SSEParser();
    const raw = `event: message\ndata: {"type":"status","message":"Initializing","step":1,"total_steps":10}\n\n`;
    const results = parser.push(raw);
    expect(results).toHaveLength(1);
    expect(results[0].ok).toBe(true);
    if (results[0].ok) {
      expect(results[0].chunk.type).toBe("status");
      const chunk = results[0].chunk;
      if (chunk.type === "status") {
        expect(chunk.message).toBe("Initializing");
        expect(chunk.step).toBe(1);
        expect(chunk.total_steps).toBe(10);
      }
    }
  });

  it("parses a done chunk", () => {
    const parser = new SSEParser();
    const raw = `event: message\ndata: {"type":"done","trip_id":"trip-1","itinerary_id":"itin-1"}\n\n`;
    const results = parser.push(raw);
    expect(results).toHaveLength(1);
    expect(results[0].ok).toBe(true);
    if (results[0].ok && results[0].chunk.type === "done") {
      expect(results[0].chunk.trip_id).toBe("trip-1");
      expect(results[0].chunk.itinerary_id).toBe("itin-1");
    }
  });

  it("parses an error chunk", () => {
    const parser = new SSEParser();
    const raw = `event: message\ndata: {"type":"error","message":"LLM failed","code":"llm_timeout"}\n\n`;
    const results = parser.push(raw);
    expect(results).toHaveLength(1);
    expect(results[0].ok).toBe(true);
    if (results[0].ok && results[0].chunk.type === "error") {
      expect(results[0].chunk.code).toBe("llm_timeout");
    }
  });

  it("parses an explanation chunk", () => {
    const parser = new SSEParser();
    const raw = `event: message\ndata: {"type":"explanation","text":"Great trip!","is_final":true}\n\n`;
    const results = parser.push(raw);
    expect(results).toHaveLength(1);
    if (results[0].ok) {
      expect(results[0].chunk.type).toBe("explanation");
    }
  });

  it("parses a day chunk", () => {
    const parser = new SSEParser();
    // Use a raw JSON string that the parser accepts — type checking happens at runtime,
    // not at parse time. The parser casts via unknown so partial DayPlan objects work.
    const raw = `event: message\ndata: {"type":"day","day":1,"data":{"day":1,"date":"2026-07-01","title":"Day 1","theme":"Explore","activities":[],"ai_notes":"","estimated_daily_cost":"5000","transport":null,"hotel":null,"meals":[],"attractions":[]}}\n\n`;
    const results = parser.push(raw);
    expect(results).toHaveLength(1);
    expect(results[0].ok).toBe(true);
    if (results[0].ok) {
      expect(results[0].chunk.type).toBe("day");
    }
  });

  it("parses multiple events in one push", () => {
    const parser = new SSEParser();
    const raw = [
      `event: message\ndata: {"type":"status","message":"Init","step":1,"total_steps":5}\n\n`,
      `event: message\ndata: {"type":"status","message":"Analyse","step":2,"total_steps":5}\n\n`,
    ].join("");
    const results = parser.push(raw);
    expect(results).toHaveLength(2);
    expect(results[0].ok).toBe(true);
    expect(results[1].ok).toBe(true);
  });
});

describe("SSEParser — partial chunk handling", () => {
  it("handles event split across two pushes", () => {
    const parser = new SSEParser();
    const event = `event: message\ndata: {"type":"status","message":"Init","step":1,"total_steps":5}\n\n`;
    const mid = Math.floor(event.length / 2);

    const first = parser.push(event.slice(0, mid));
    expect(first).toHaveLength(0); // Incomplete event

    const second = parser.push(event.slice(mid));
    expect(second).toHaveLength(1);
    expect(second[0].ok).toBe(true);
  });

  it("handles data field split at JSON boundary", () => {
    const parser = new SSEParser();
    const part1 = `event: message\ndata: {"type":"status","message":"Init","step":1,`;
    const part2 = `"total_steps":5}\n\n`;
    parser.push(part1);
    const results = parser.push(part2);
    expect(results).toHaveLength(1);
    expect(results[0].ok).toBe(true);
  });

  it("handles three-way split", () => {
    const parser = new SSEParser();
    const event = `event: message\ndata: {"type":"done","trip_id":"t1","itinerary_id":"i1"}\n\n`;
    parser.push(event.slice(0, 20));
    parser.push(event.slice(20, 50));
    const results = parser.push(event.slice(50));
    expect(results).toHaveLength(1);
    expect(results[0].ok).toBe(true);
  });
});

describe("SSEParser — error recovery", () => {
  it("returns error result for malformed JSON", () => {
    const parser = new SSEParser();
    const raw = `event: message\ndata: {not valid json}\n\n`;
    const results = parser.push(raw);
    expect(results).toHaveLength(1);
    expect(results[0].ok).toBe(false);
    if (!results[0].ok) {
      expect(results[0].error).toContain("JSON parse error");
    }
  });

  it("continues after malformed JSON chunk", () => {
    const parser = new SSEParser();
    const bad = `event: message\ndata: {invalid}\n\n`;
    const good = `event: message\ndata: {"type":"done","trip_id":"t1","itinerary_id":"i1"}\n\n`;
    const r1 = parser.push(bad);
    const r2 = parser.push(good);
    expect(r1[0].ok).toBe(false);
    expect(r2[0].ok).toBe(true);
  });

  it("returns error result for unknown event type", () => {
    const parser = new SSEParser();
    const raw = `event: message\ndata: {"type":"unknown_future_event","foo":"bar"}\n\n`;
    const results = parser.push(raw);
    expect(results).toHaveLength(1);
    expect(results[0].ok).toBe(false);
    if (!results[0].ok) {
      expect(results[0].error).toContain("Unknown SSE event type");
    }
  });

  it("returns error result when type field is missing", () => {
    const parser = new SSEParser();
    const raw = `event: message\ndata: {"message":"no type"}\n\n`;
    const results = parser.push(raw);
    expect(results[0].ok).toBe(false);
  });

  it("returns error result when data is not an object", () => {
    const parser = new SSEParser();
    const raw = `event: message\ndata: "just a string"\n\n`;
    const results = parser.push(raw);
    expect(results[0].ok).toBe(false);
  });
});

describe("SSEParser — SSE spec compliance", () => {
  it("ignores comment lines (starting with ':')", () => {
    const parser = new SSEParser();
    const raw = `: this is a comment\nevent: message\ndata: {"type":"done","trip_id":"t","itinerary_id":"i"}\n\n`;
    const results = parser.push(raw);
    expect(results).toHaveLength(1);
    expect(results[0].ok).toBe(true);
  });

  it("ignores empty events (blank line only)", () => {
    const parser = new SSEParser();
    const results = parser.push("\n\n");
    expect(results).toHaveLength(0);
  });

  it("handles \\r\\n line endings", () => {
    const parser = new SSEParser();
    const raw = `event: message\r\ndata: {"type":"status","message":"Init","step":1,"total_steps":5}\r\n\r\n`;
    const results = parser.push(raw);
    expect(results).toHaveLength(1);
    expect(results[0].ok).toBe(true);
  });

  it("ignores id and retry fields without crashing", () => {
    const parser = new SSEParser();
    const raw = `id: 42\nretry: 3000\nevent: message\ndata: {"type":"done","trip_id":"t","itinerary_id":"i"}\n\n`;
    const results = parser.push(raw);
    expect(results).toHaveLength(1);
    expect(results[0].ok).toBe(true);
  });

  it("handles field with no space after colon", () => {
    const parser = new SSEParser();
    const raw = `event:message\ndata:{"type":"done","trip_id":"t","itinerary_id":"i"}\n\n`;
    const results = parser.push(raw);
    expect(results).toHaveLength(1);
    expect(results[0].ok).toBe(true);
  });

  it("flush returns remaining buffer content if non-empty", () => {
    const parser = new SSEParser();
    parser.push(`event: message\ndata: {"type":"done","trip_id":"t","itinerary_id":"i"}`);
    // No trailing \n\n — stream ended abruptly
    const results = parser.flush();
    expect(results).toHaveLength(1);
  });

  it("reset clears the buffer", () => {
    const parser = new SSEParser();
    parser.push(`event: message\ndata: partial`);
    parser.reset();
    const results = parser.flush();
    expect(results).toHaveLength(0);
  });
});

describe("SSEParser — createSSEParser factory", () => {
  it("returns a new SSEParser instance", () => {
    const parser = createSSEParser();
    expect(parser).toBeInstanceOf(SSEParser);
  });

  it("returned instances are independent", () => {
    const p1 = createSSEParser();
    const p2 = createSSEParser();
    p1.push(`event: message\ndata: partial`);
    expect(p2.flush()).toHaveLength(0);
  });
});

// ---------------------------------------------------------------------------
// ── State Machine Tests ──────────────────────────────────────────────────────
// ---------------------------------------------------------------------------

describe("State Machine — initial state", () => {
  it("starts in idle", () => {
    expect(INITIAL_MACHINE_STATE).toBe("idle");
  });
});

describe("State Machine — legal transitions", () => {
  const legalTransitions: [GenerationMachineState, GenerationEvent, GenerationMachineState][] = [
    ["idle", "START", "connecting"],
    ["connecting", "CONNECTED", "streaming"],
    ["connecting", "FAIL", "failed"],
    ["connecting", "CANCEL", "cancelled"],
    ["streaming", "DONE", "completed"],
    ["streaming", "FAIL", "failed"],
    ["streaming", "CANCEL", "cancelled"],
    ["completed", "RESET", "idle"],
    ["failed", "RESET", "idle"],
    ["cancelled", "RESET", "idle"],
    ["completed", "START", "connecting"],
    ["failed", "START", "connecting"],
    ["cancelled", "START", "connecting"],
  ];

  legalTransitions.forEach(([from, event, to]) => {
    it(`${from} + ${event} → ${to}`, () => {
      expect(transition(from, event)).toBe(to);
    });
  });
});

describe("State Machine — illegal transitions (no-op)", () => {
  const illegalTransitions: [GenerationMachineState, GenerationEvent][] = [
    ["idle", "CONNECTED"],
    ["idle", "DONE"],
    ["idle", "FAIL"],
    ["idle", "CANCEL"],
    ["streaming", "START"],
    ["connecting", "DONE"],
    ["completed", "DONE"],
    ["completed", "CONNECTED"],
    ["completed", "FAIL"],
    ["failed", "DONE"],
    ["failed", "CONNECTED"],
    ["cancelled", "DONE"],
  ];

  illegalTransitions.forEach(([from, event]) => {
    it(`${from} + ${event} → stays in ${from}`, () => {
      expect(transition(from, event)).toBe(from);
    });
  });
});

describe("State Machine — canTransition", () => {
  it("returns true for legal transition", () => {
    expect(canTransition("idle", "START")).toBe(true);
  });

  it("returns false for illegal transition", () => {
    expect(canTransition("idle", "DONE")).toBe(false);
  });
});

describe("State Machine — isTerminal", () => {
  it("completed is terminal", () => { expect(isTerminal("completed")).toBe(true); });
  it("failed is terminal", () => { expect(isTerminal("failed")).toBe(true); });
  it("cancelled is terminal", () => { expect(isTerminal("cancelled")).toBe(true); });
  it("idle is not terminal", () => { expect(isTerminal("idle")).toBe(false); });
  it("connecting is not terminal", () => { expect(isTerminal("connecting")).toBe(false); });
  it("streaming is not terminal", () => { expect(isTerminal("streaming")).toBe(false); });
});

describe("State Machine — isActive", () => {
  it("connecting is active", () => { expect(isActive("connecting")).toBe(true); });
  it("streaming is active", () => { expect(isActive("streaming")).toBe(true); });
  it("idle is not active", () => { expect(isActive("idle")).toBe(false); });
  it("completed is not active", () => { expect(isActive("completed")).toBe(false); });
  it("failed is not active", () => { expect(isActive("failed")).toBe(false); });
  it("cancelled is not active", () => { expect(isActive("cancelled")).toBe(false); });
});

// ---------------------------------------------------------------------------
// ── GenerationStreamService Tests ────────────────────────────────────────────
// ---------------------------------------------------------------------------

/**
 * Helper: create a mock ReadableStream from an array of SSE event strings.
 * Encodes each string as Uint8Array.
 */
function makeSSEStream(events: string[]): ReadableStream<Uint8Array> {
  const encoder = new TextEncoder();
  return new ReadableStream({
    start(controller) {
      for (const event of events) {
        controller.enqueue(encoder.encode(event));
      }
      controller.close();
    },
  });
}

/**
 * Helper: mock a successful fetch response with an SSE stream.
 */
function mockFetch(events: string[], status = 200) {
  return vi.fn().mockResolvedValue({
    ok: status >= 200 && status < 300,
    status,
    statusText: status === 200 ? "OK" : "Error",
    headers: {
      get: (name: string) => {
        if (name === "content-type") return "text/event-stream";
        return null;
      },
    },
    body: makeSSEStream(events),
    json: async () => ({ detail: "Error detail" }),
  });
}

describe("GenerationStreamService — subscribeToStream", () => {
  let service: GenerationStreamService;

  beforeEach(() => {
    service = new GenerationStreamService();
    vi.stubGlobal("fetch", mockFetch([
      `event: message\ndata: {"type":"status","message":"Initializing","step":1,"total_steps":10}\n\n`,
      `event: message\ndata: {"type":"done","trip_id":"trip-1","itinerary_id":"itin-1"}\n\n`,
    ]));
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("emits chunks to onChunk handlers", async () => {
    const chunks: unknown[] = [];
    const sub = service.subscribeToStream("trip-1");
    sub.onChunk((c) => chunks.push(c));

    // Wait for async fetch to complete
    await new Promise((r) => setTimeout(r, 50));
    expect(chunks.length).toBeGreaterThan(0);
    expect((chunks[0] as { type: string }).type).toBe("status");
  });

  it("emits done event to onDone handlers", async () => {
    const dones: unknown[] = [];
    const sub = service.subscribeToStream("trip-1");
    sub.onDone((d) => dones.push(d));

    await new Promise((r) => setTimeout(r, 50));
    expect(dones).toHaveLength(1);
    expect((dones[0] as { itinerary_id: string }).itinerary_id).toBe("itin-1");
  });

  it("emits status chunks before done", async () => {
    const order: string[] = [];
    const sub = service.subscribeToStream("trip-1");
    sub
      .onChunk((c) => order.push(c.type))
      .onDone(() => order.push("done-event"));

    await new Promise((r) => setTimeout(r, 50));
    expect(order).toEqual(["status", "done", "done-event"]);
  });
});

describe("GenerationStreamService — HTTP error handling", () => {
  let service: GenerationStreamService;

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("emits error when HTTP status is 409", async () => {
    service = new GenerationStreamService();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: false,
      status: 409,
      statusText: "Conflict",
      headers: { get: () => null },
      json: async () => ({ detail: "Trip is already generating" }),
    }));

    const errors: unknown[] = [];
    const sub = service.subscribeToStream("trip-1");
    sub.onError((e) => errors.push(e));

    await new Promise((r) => setTimeout(r, 50));
    expect(errors).toHaveLength(1);
    expect(errors[0]).toBeInstanceOf(Error);
  });

  it("emits error when HTTP status is 404", async () => {
    service = new GenerationStreamService();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: false,
      status: 404,
      statusText: "Not Found",
      headers: { get: () => null },
      json: async () => ({ detail: "Trip not found" }),
    }));

    const errors: unknown[] = [];
    service.subscribeToStream("trip-1").onError((e) => errors.push(e));

    await new Promise((r) => setTimeout(r, 50));
    expect(errors).toHaveLength(1);
  });

  it("emits error on network failure", async () => {
    service = new GenerationStreamService();
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("Network failure")));

    const errors: unknown[] = [];
    service.subscribeToStream("trip-1").onError((e) => errors.push(e));

    await new Promise((r) => setTimeout(r, 50));
    expect(errors).toHaveLength(1);
    expect((errors[0] as Error).message).toContain("Network failure");
  });
});

describe("GenerationStreamService — cancellation", () => {
  let service: GenerationStreamService;

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("cancel() emits an AbortError via onError", async () => {
    service = new GenerationStreamService();

    // Create a stream that hangs (never closes)
    const encoder = new TextEncoder();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      headers: { get: () => "text/event-stream" },
      body: new ReadableStream({
        start(controller) {
          // Enqueue one chunk then hang
          controller.enqueue(encoder.encode(
            `event: message\ndata: {"type":"status","message":"Init","step":1,"total_steps":5}\n\n`
          ));
          // Never close — simulates a hanging stream
        },
      }),
    }));

    const errors: unknown[] = [];
    const sub = service.subscribeToStream("trip-1");
    sub.onError((e) => errors.push(e));

    // Let it start
    await new Promise((r) => setTimeout(r, 20));

    // Cancel
    sub.cancel();

    // Wait for abort to propagate
    await new Promise((r) => setTimeout(r, 50));

    expect(errors).toHaveLength(1);
    expect(errors[0]).toBeInstanceOf(Error);
    expect((errors[0] as Error).name).toBe("AbortError");
  });

  it("cancelGeneration() aborts the stream", async () => {
    service = new GenerationStreamService();

    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      headers: { get: () => "text/event-stream" },
      body: new ReadableStream({
        start() { /* hang */ },
      }),
    }));

    const errors: unknown[] = [];
    service.subscribeToStream("trip-1").onError((e) => errors.push(e));

    await new Promise((r) => setTimeout(r, 10));
    await service.cancelGeneration("trip-1");
    await new Promise((r) => setTimeout(r, 50));

    expect(errors).toHaveLength(1);
  });
});

describe("GenerationStreamService — backend ErrorChunk", () => {
  let service: GenerationStreamService;

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("emits error via onError when backend sends ErrorChunk", async () => {
    service = new GenerationStreamService();
    vi.stubGlobal("fetch", mockFetch([
      `event: message\ndata: {"type":"status","message":"Init","step":1,"total_steps":5}\n\n`,
      `event: message\ndata: {"type":"error","message":"LLM failed","code":"llm_timeout"}\n\n`,
    ]));

    const errors: unknown[] = [];
    service.subscribeToStream("trip-1").onError((e) => errors.push(e));

    await new Promise((r) => setTimeout(r, 50));
    expect(errors).toHaveLength(1);
    // Should be the ErrorChunk object, not an Error instance
    expect((errors[0] as { type: string }).type).toBe("error");
    expect((errors[0] as { code: string }).code).toBe("llm_timeout");
  });
});

describe("GenerationStreamService — malformed chunks in stream", () => {
  let service: GenerationStreamService;

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("continues streaming after a malformed chunk", async () => {
    service = new GenerationStreamService();
    vi.stubGlobal("fetch", mockFetch([
      `event: message\ndata: {invalid json}\n\n`, // malformed
      `event: message\ndata: {"type":"done","trip_id":"t1","itinerary_id":"i1"}\n\n`, // good
    ]));

    const dones: unknown[] = [];
    service.subscribeToStream("trip-1").onDone((d) => dones.push(d));

    await new Promise((r) => setTimeout(r, 50));
    expect(dones).toHaveLength(1);
  });
});

describe("GenerationStreamService — startGeneration", () => {
  it("resolves without error (no-op in Phase 9H-B)", async () => {
    const service = new GenerationStreamService();
    await expect(service.startGeneration({ tripId: "trip-1" })).resolves.toBeUndefined();
  });
});

// ---------------------------------------------------------------------------
// ── Generation Store Tests ───────────────────────────────────────────────────
// ---------------------------------------------------------------------------

// Import after mocking to get fresh state
import { useGenerationStore, selectDaysArray, selectLastError } from "@/store/generation.store";

describe("Generation Store — initial state", () => {
  beforeEach(() => {
    useGenerationStore.getState().reset();
  });

  it("starts in idle machine state", () => {
    expect(useGenerationStore.getState().machineState).toBe("idle");
  });

  it("starts with zero progress", () => {
    expect(useGenerationStore.getState().progress).toBe(0);
  });

  it("starts with empty events", () => {
    expect(useGenerationStore.getState().events).toHaveLength(0);
  });

  it("starts with empty days map", () => {
    expect(useGenerationStore.getState().days.size).toBe(0);
  });

  it("starts with null itineraryId", () => {
    expect(useGenerationStore.getState().itineraryId).toBeNull();
  });

  it("starts with null errorMessage", () => {
    expect(useGenerationStore.getState().errorMessage).toBeNull();
  });
});

describe("Generation Store — applyEvent", () => {
  beforeEach(() => {
    useGenerationStore.getState().reset();
  });

  it("transitions idle → connecting on START", () => {
    useGenerationStore.getState().applyEvent("START");
    expect(useGenerationStore.getState().machineState).toBe("connecting");
  });

  it("transitions connecting → streaming on CONNECTED", () => {
    useGenerationStore.getState().applyEvent("START");
    useGenerationStore.getState().applyEvent("CONNECTED");
    expect(useGenerationStore.getState().machineState).toBe("streaming");
  });

  it("ignores illegal transitions (no-op)", () => {
    // idle + DONE is illegal — stays idle
    useGenerationStore.getState().applyEvent("DONE");
    expect(useGenerationStore.getState().machineState).toBe("idle");
  });
});

describe("Generation Store — receiveChunk", () => {
  beforeEach(() => {
    useGenerationStore.getState().reset();
  });

  it("appends chunks to events array", () => {
    const chunk = { type: "status" as const, message: "Init", step: 1, total_steps: 10 };
    useGenerationStore.getState().receiveChunk(chunk);
    expect(useGenerationStore.getState().events).toHaveLength(1);
  });

  it("updates progress from StatusChunk", () => {
    const chunk = { type: "status" as const, message: "Mid", step: 5, total_steps: 10 };
    useGenerationStore.getState().receiveChunk(chunk);
    expect(useGenerationStore.getState().progress).toBe(50);
  });

  it("updates currentStep from StatusChunk", () => {
    const chunk = { type: "status" as const, message: "Analyzing trip", step: 7, total_steps: 10 };
    useGenerationStore.getState().receiveChunk(chunk);
    expect(useGenerationStore.getState().currentStep).toBe("Analyzing trip");
  });

  it("stores DayChunk in days map", () => {
    // Cast via unknown to avoid strict DayPlan type checking in test fixtures
    const day1Chunk = {
      type: "day" as const,
      day: 1,
      data: {
        day: 1,
        date: "2026-07-01",
        title: "Day 1",
        theme: "Explore",
        transport: null,
        hotel: null,
        meals: [],
        attractions: [],
        activities: [],
        ai_notes: "",
        estimated_daily_cost: "5000",
      },
    } as unknown as import("@/lib/types").ItineraryChunk;
    useGenerationStore.getState().receiveChunk(day1Chunk);
    expect(useGenerationStore.getState().days.size).toBe(1);
  });

  it("does not update progress for non-status chunks", () => {
    // Set progress first
    useGenerationStore.getState().receiveChunk({
      type: "status" as const, message: "Init", step: 5, total_steps: 10,
    });
    const before = useGenerationStore.getState().progress;

    // Receive a non-status chunk
    useGenerationStore.getState().receiveChunk({
      type: "explanation" as const, text: "Some notes", is_final: true,
    });
    expect(useGenerationStore.getState().progress).toBe(before);
  });
});

describe("Generation Store — recordDone", () => {
  beforeEach(() => {
    useGenerationStore.getState().reset();
    useGenerationStore.getState().applyEvent("START");
    useGenerationStore.getState().applyEvent("CONNECTED");
  });

  it("sets itineraryId", () => {
    useGenerationStore.getState().recordDone({
      type: "done", trip_id: "trip-1", itinerary_id: "itin-1",
    });
    expect(useGenerationStore.getState().itineraryId).toBe("itin-1");
  });

  it("sets tripId", () => {
    useGenerationStore.getState().recordDone({
      type: "done", trip_id: "trip-1", itinerary_id: "itin-1",
    });
    expect(useGenerationStore.getState().tripId).toBe("trip-1");
  });

  it("sets progress to 100", () => {
    useGenerationStore.getState().recordDone({
      type: "done", trip_id: "trip-1", itinerary_id: "itin-1",
    });
    expect(useGenerationStore.getState().progress).toBe(100);
  });

  it("transitions machine state to completed", () => {
    useGenerationStore.getState().recordDone({
      type: "done", trip_id: "trip-1", itinerary_id: "itin-1",
    });
    expect(useGenerationStore.getState().machineState).toBe("completed");
  });
});

describe("Generation Store — recordFailure", () => {
  beforeEach(() => {
    useGenerationStore.getState().reset();
    useGenerationStore.getState().applyEvent("START");
  });

  it("sets errorMessage", () => {
    useGenerationStore.getState().recordFailure("LLM failed");
    expect(useGenerationStore.getState().errorMessage).toBe("LLM failed");
  });

  it("sets errorCode when provided", () => {
    useGenerationStore.getState().recordFailure("timeout", "llm_timeout");
    expect(useGenerationStore.getState().errorCode).toBe("llm_timeout");
  });

  it("transitions machine state to failed", () => {
    useGenerationStore.getState().recordFailure("error");
    expect(useGenerationStore.getState().machineState).toBe("failed");
  });
});

describe("Generation Store — reset", () => {
  it("clears all state and returns to idle", () => {
    const store = useGenerationStore.getState();
    store.applyEvent("START");
    store.receiveChunk({ type: "status", message: "Init", step: 1, total_steps: 5 });
    store.reset();

    expect(useGenerationStore.getState().machineState).toBe("idle");
    expect(useGenerationStore.getState().events).toHaveLength(0);
    expect(useGenerationStore.getState().progress).toBe(0);
    expect(useGenerationStore.getState().days.size).toBe(0);
  });
});

describe("Generation Store — selector helpers", () => {
  beforeEach(() => {
    useGenerationStore.getState().reset();
  });

  it("selectDaysArray returns sorted days", () => {
    const state = useGenerationStore.getState();
    const makeDay = (n: number) => ({
      type: "day" as const,
      day: n,
      data: { day: n, date: "2026-07-01", title: `Day ${n}`, theme: "Explore", transport: null, hotel: null, meals: [], attractions: [], activities: [], ai_notes: "", estimated_daily_cost: "5000" },
    } as unknown as import("@/lib/types").ItineraryChunk);
    state.receiveChunk(makeDay(3));
    state.receiveChunk(makeDay(1));
    state.receiveChunk(makeDay(2));

    const days = selectDaysArray(useGenerationStore.getState());
    expect(days.map((d) => d.day)).toEqual([1, 2, 3]);
  });

  it("selectLastError returns last error chunk", () => {
    const store = useGenerationStore.getState();
    store.receiveChunk({ type: "error", message: "Error 1", code: "code1" });
    store.receiveChunk({ type: "error", message: "Error 2", code: "code2" });

    const lastError = selectLastError(useGenerationStore.getState());
    expect(lastError?.code).toBe("code2");
  });

  it("selectLastError returns undefined when no errors", () => {
    const lastError = selectLastError(useGenerationStore.getState());
    expect(lastError).toBeUndefined();
  });
});
