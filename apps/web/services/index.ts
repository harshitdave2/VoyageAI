/**
 * services/index.ts — barrel export.
 *
 * Import service interfaces from here:
 *   import type { AuthService, TripService, GenerationService } from "@/services";
 */

export type { AuthService, UserProfile } from "./auth.service";

export type { TripService, TripListParams } from "./trip.service";
export { tripService } from "./trip.service";

export { itineraryService } from "./itinerary.service";

export type {
  GenerationService,
  GenerationParams,
  StreamSubscription,
} from "./generation.service";

export { GenerationStreamService, generationStreamService } from "./generation/generation-stream.service";
export { SSEParser, createSSEParser } from "./generation/sse-parser";
export type { RawSSEEvent, ParseResult } from "./generation/sse-parser";
export {
  transition,
  canTransition,
  isTerminal,
  isActive,
  INITIAL_MACHINE_STATE,
} from "./generation/state-machine";
export type { GenerationMachineState, GenerationEvent } from "./generation/state-machine";
