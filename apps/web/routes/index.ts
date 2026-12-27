/**
 * routes/index.ts — barrel export.
 *
 * Import routing utilities from here:
 *   import { ROUTES, buildTripPath, ROUTE_META } from "@/routes";
 */

export {
  ROUTES,
  buildTripPath,
  buildGeneratePath,
  buildItineraryPath,
  buildStreamUrl,
} from "./paths";
export type { Route } from "./paths";

export { ROUTE_META, getRouteMeta } from "./meta";
export type { RouteMeta } from "./meta";
