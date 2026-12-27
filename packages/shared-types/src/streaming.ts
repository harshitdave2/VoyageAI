/**
 * SSE streaming chunk types — mirrors schemas/streaming.py
 *
 * The `type` field is the discriminant. Use a switch statement on
 * `chunk.type` to narrow the TypeScript type automatically.
 *
 * Usage:
 *   const chunk = JSON.parse(event.data) as ItineraryChunk;
 *   switch (chunk.type) {
 *     case "status": // chunk is StatusChunk
 *     case "day":    // chunk is DayChunk
 *     ...
 *   }
 */

import type { BudgetAllocation } from "./budget";
import type { DayPlan } from "./itinerary";
import type { TransportDecision } from "./transport";

export interface StatusChunk {
  type: "status";
  message: string;
  step: number;
  total_steps: number;
}

export interface TransportChunk {
  type: "transport";
  data: TransportDecision;
}

export interface BudgetChunk {
  type: "budget";
  data: BudgetAllocation;
}

export interface DayChunk {
  type: "day";
  day: number;
  data: DayPlan;
}

export interface ExplanationChunk {
  type: "explanation";
  text: string;
  is_final: boolean;
}

export interface DoneChunk {
  type: "done";
  trip_id: string;
  itinerary_id: string;
}

export interface ErrorChunk {
  type: "error";
  message: string;
  code: string;
}

/**
 * Heartbeat chunk emitted by the backend every ~25s during long AI calls.
 * The client uses this to reset its idle timeout without any state change.
 */
export interface KeepAliveChunk {
  type: "keepalive";
}

/** Discriminated union of all SSE chunk types. */
export type ItineraryChunk =
  | StatusChunk
  | TransportChunk
  | BudgetChunk
  | DayChunk
  | ExplanationChunk
  | DoneChunk
  | ErrorChunk
  | KeepAliveChunk;

/** Helper: compute progress percentage from a StatusChunk. */
export function getProgressPct(chunk: StatusChunk): number {
  return Math.round((chunk.step / chunk.total_steps) * 100);
}
