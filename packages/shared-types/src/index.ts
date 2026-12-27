/**
 * @travel-planner/shared-types
 *
 * Canonical type definitions shared across all TypeScript consumers.
 * Every export from this package mirrors a Python Pydantic schema exactly.
 *
 * Phase 2+: Replace manual definitions with auto-generated types:
 *   npx openapi-typescript http://localhost:8000/api/openapi.json \
 *     --output packages/shared-types/src/generated.ts
 */

// Enums (as const objects + type aliases)
export * from "./enums";

// Constants and display labels
export * from "./constants";

// Domain types
export type { BudgetAllocation, BudgetSummary, DailyBudget } from "./budget";
export type { TravelerPreferences } from "./preferences";
export type {
  AttractionRecommendation,
  HotelRecommendation,
  RecommendationContext,
  RestaurantRecommendation,
  ScoringMetadata,
} from "./recommendations";
export type { SeatClassOption, TransportDecision, TransportOption } from "./transport";
export type { TripRequest, TripResponse, TripSummary, TravelOption, JourneyLeg } from "./trip";
export type {
  DayActivity,
  DayPlan,
  GenerationMetadata,
  ItineraryResponse,
  ItinerarySummary,
} from "./itinerary";

// Streaming
export type {
  BudgetChunk,
  DayChunk,
  DoneChunk,
  ErrorChunk,
  ExplanationChunk,
  ItineraryChunk,
  StatusChunk,
  TransportChunk,
} from "./streaming";
export { getProgressPct } from "./streaming";

// API contracts
export type {
  CreateTripResponse,
  ErrorDetail,
  ErrorResponse,
  GenerateItineraryRequest,
  GenerateItineraryResponse,
  HealthResponse,
  ItineraryDetailResponse,
  ItineraryVersionListResponse,
  LoginRequest,
  PaginatedResponse,
  PaginationMeta,
  RefreshRequest,
  RegisterRequest,
  ServiceStatus,
  ShareTripResponse,
  TokenResponse,
  TripDetailResponse,
  TripListResponse,
  UpdateTripRequest,
} from "./api";

// Validation
export type { TripFormValues, ValidationResult } from "./validation";
export {
  merge,
  validateBudget,
  validateCurrency,
  validateDepartureDate,
  validateDietaryPreferences,
  validateNumDays,
  validateNumTravelers,
  validateOriginDestination,
  validateReturnDate,
  validateTransportModes,
  validateTripForm,
} from "./validation";
