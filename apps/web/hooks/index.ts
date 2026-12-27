/**
 * hooks/index.ts — barrel export.
 *
 * Import hooks from here:
 *   import { useAuth, useTrip, useTripList, useGeneration } from "@/hooks";
 */

export { useApiQuery, useApiMutation } from "./useApi";
export { useAuth } from "./useAuth";
export type { UseAuthReturn } from "./useAuth";
export { useTrip, useTripList, useCreateTrip, useDeleteTrip, useUpdateTrip, tripKeys } from "./useTrip";
export { useGeneration } from "./useGeneration";
export { useItinerary, itineraryKeys } from "./useItinerary";
export type { UseGenerationReturn, GenerationState, GenerationStatus } from "./useGeneration";
export { useToast } from "./useToast";
export { useTrips } from "./useTrips";
export { useWizard } from "./useWizard";
export type { UseWizardReturn } from "./useWizard";
export { useWizardSubmit } from "./useWizardSubmit";
export type { UseWizardSubmitReturn, WizardFieldErrors } from "./useWizardSubmit";
