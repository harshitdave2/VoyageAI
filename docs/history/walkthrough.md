# Phase 9H-B — Streaming Core Engine — Walkthrough

## Summary

Phase 9H-B implements the complete frontend streaming engine that connects to the backend `POST /api/v1/generate` SSE endpoint. Engine-only. No UI, no CSS, no animations.

---

## 1. Backend Audit Summary

| Property | Value |
|---|---|
| Method | `POST /api/v1/generate` |
| Auth | `Authorization: Bearer <token>` |
| Request body | `{ "trip_id": "<UUID>" }` |
| Response type | `text/event-stream` |
| SSE event name | `message` (all events use this) |
| SSE discriminant | `type` field inside `data` JSON |
| HTTP 409 | Trip not in PENDING status |
| HTTP 404 | Trip not found |
| HTTP 403 | Not trip owner |

**SSE Event Flow (proven from orchestrator.py):**

```
status("Initializing", 1/N)
→ status("Allocating budget", 2/N)
→ status("Finding transport", 3/N)
→ status("Building constraints", 4/N)
→ status("Discovering attractions", 5/N)
→ status("Discovering hotels", 6/N)
→ status("Analyzing trip", 7/N)
→ status("Creating day strategies", 8/N)
→ status("Generating itinerary", 9/N)
→ day(1..num_days) × num_days
→ explanation (optional)
→ status("Saving itinerary", 9+N+1/total)
→ done(trip_id, itinerary_id)
```

**UNKNOWN:**
- Heartbeat/keepalive events: none found
- `id:` or `retry:` fields: not emitted by backend

---

## 2. Files Created

| File | Purpose |
|---|---|
| [`sse-parser.ts`](file:///d:/files/Travel%20Planner/apps/web/services/generation/sse-parser.ts) | Pure SSE parser — reconstructs partial chunks, parses events |
| [`state-machine.ts`](file:///d:/files/Travel%20Planner/apps/web/services/generation/state-machine.ts) | Deterministic state machine with explicit transition table |
| [`generation-stream.service.ts`](file:///d:/files/Travel%20Planner/apps/web/services/generation/generation-stream.service.ts) | Concrete SSE service using `fetch()` + `ReadableStream` |
| [`generation.store.ts`](file:///d:/files/Travel%20Planner/apps/web/store/generation.store.ts) | Zustand store for generation state |
| [`tests/services/generation-stream.test.ts`](file:///d:/files/Travel%20Planner/apps/web/tests/services/generation-stream.test.ts) | Comprehensive tests (parser, state machine, service, store) |
| [`tests/hooks/useGeneration.extended.test.tsx`](file:///d:/files/Travel%20Planner/apps/web/tests/hooks/useGeneration.extended.test.tsx) | Extended hook tests (wired implementation) |

---

## 3. Files Modified

| File | Change |
|---|---|
| [`hooks/useGeneration.ts`](file:///d:/files/Travel%20Planner/apps/web/hooks/useGeneration.ts) | Replaced stub with wired implementation |
| [`store/index.ts`](file:///d:/files/Travel%20Planner/apps/web/store/index.ts) | Added `useGenerationStore` exports |
| [`services/index.ts`](file:///d:/files/Travel%20Planner/apps/web/services/index.ts) | Added service, parser, state machine exports |
| [`tests/hooks/useGeneration.test.tsx`](file:///d:/files/Travel%20Planner/apps/web/tests/hooks/useGeneration.test.tsx) | Added mock for stream service (Phase 9A backward compat) |

---

## 4. Architecture Diagram

```
useGeneration (hook)
     │
     ├─ reads state from ──────────────► useGenerationStore (Zustand)
     │                                       │
     │                                       └─ transitions via ──► StateMachine
     │
     └─ calls ────────────────────────► generationStreamService
                                            │
                                            ├─ uses ───────────────► SSEParser
                                            │
                                            └─ fetch() POST /api/v1/generate
                                                        │
                                                        └─ ReadableStream ──► chunks
```

---

## 5. State Machine Diagram

```
         START
idle ──────────────► connecting
                         │
          CONNECTED ─────┤──────────────► streaming
                         │                   │
               FAIL ─────┤                   ├─── DONE ──────► completed ──┐
               CANCEL ───┤                   ├─── FAIL ──────► failed ─────┤
                         │                   └─── CANCEL ────► cancelled ──┤
                         ↓                                                  │
                       failed                                               │
                       cancelled                               RESET ───────┘
                                                                    │
                                                                    ▼
                                                                  idle
```

Illegal transitions: silently ignored (no-op, no throw).

---

## 6. Event Flow Diagram

```
Browser                        Frontend Service                   Backend
──────                         ────────────────                   ───────
start()           POST /api/v1/generate { trip_id }
   │              ─────────────────────────────────►
   │                                                Lock trip (SELECT FOR UPDATE)
   │                                                Transition → GENERATING
   │              ◄── text/event-stream ────────────
   │              
   │              event: message
   │              data: {"type":"status","step":1,...}  ─► receiveChunk() → store
   │              
   │              event: message
   │              data: {"type":"day","day":1,...}       ─► receiveChunk() → store
   │              
   │              [... more events ...]
   │              
   │              event: message
   │              data: {"type":"done","itinerary_id":"..."}
   │                                                  ─► recordDone() → completed
   
cancel()          AbortController.abort()
   │              ─► reader.cancel()
   │              Backend: GeneratorExit → trip FAILED
```

---

## 7. Test Summary

| Suite | Tests | Result |
|---|---|---|
| SSEParser — basic event parsing | 6 | ✅ PASS |
| SSEParser — partial chunk handling | 3 | ✅ PASS |
| SSEParser — error recovery | 5 | ✅ PASS |
| SSEParser — SSE spec compliance | 7 | ✅ PASS |
| SSEParser — factory | 2 | ✅ PASS |
| State Machine — legal transitions | 13 | ✅ PASS |
| State Machine — illegal transitions | 12 | ✅ PASS |
| State Machine — helpers | 8 | ✅ PASS |
| GenerationStreamService | 11 | ✅ PASS |
| Generation Store | 18 | ✅ PASS |
| useGeneration (foundation, Phase 9A compat) | 13 | ✅ PASS |
| useGeneration (extended, Phase 9H-B wired) | 34 | ✅ PASS |
| **Total new tests** | **132** | **✅ ALL PASS** |
| **Total suite (all phases)** | **521** | **✅ ALL PASS** |

---

## 8. Validation Summary

| Command | Result |
|---|---|
| `npm run type-check` | ✅ PASS — zero TypeScript errors |
| `npm run test` | ✅ PASS — 521/521 tests |
| `npm run build` | ✅ PASS — production bundle compiled |

---

## 9. Remaining Work for Phase 9H-C

Phase 9H-C should implement the **generation page UI** that consumes this engine:

1. **`/trips/[tripId]/generate` page** — wire `useGeneration` hook to UI components
2. **Progress bar component** — consumes `progress` and `currentStep` from hook
3. **Day card streaming display** — renders `days` map from store as days arrive
4. **Completion redirect** — on `completed`, navigate to itinerary view
5. **Error state handling** — display `errorMessage` when `state === "failed"`
6. **Cancel UI** — button that calls `cancel()` from hook
7. **Retry logic** — `reset()` + `start()` pattern for retry after failure

> [!NOTE]
> Phase 9H-B delivered the engine layer only. Phase 9H-C is pure UI integration — zero engine changes expected. The streaming engine is production-ready.
