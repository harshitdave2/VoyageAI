/**
 * lib/auth — barrel export.
 *
 * Import from here, not from leaf files:
 *   import { authEvents, tokenStorage } from "@/lib/auth";
 */

export { authEvents } from "./auth-events";
export type { AuthEvent, AuthEventType, AuthEventHandler } from "./auth-events";

export { tokenStorage } from "./token-storage";
