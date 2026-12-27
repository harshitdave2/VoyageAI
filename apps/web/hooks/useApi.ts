/**
 * useApi — TanStack Query wrappers with ApiError normalization.
 *
 * Thin wrappers over useQuery and useMutation that:
 *   1. Surface `ApiError` instances (not raw AxiosErrors) to components
 *   2. Provide consistent TypeScript generics
 *   3. Accept all standard React Query options as overrides
 *
 * All data-fetching hooks (useTrip, useTripList, etc.) should be built
 * on top of these primitives — never call useQuery directly in features.
 *
 * Usage:
 *   const { data, isLoading, error } = useApiQuery({
 *     queryKey: ["trips", tripId],
 *     queryFn: () => tripService.getTrip(tripId),
 *   });
 *   if (error) { // error is ApiError | null }
 */

"use client";

import {
  useQuery,
  useMutation,
  type UseQueryOptions,
  type UseMutationOptions,
  type QueryKey,
} from "@tanstack/react-query";
import { isApiError, normalizeApiError, type ApiError } from "@/lib/api";

// ---------------------------------------------------------------------------
// useApiQuery
// ---------------------------------------------------------------------------

type UseApiQueryOptions<TData> = Omit<
  UseQueryOptions<TData, ApiError>,
  "queryFn"
> & {
  queryFn: () => Promise<TData>;
};

/**
 * Wrapper over useQuery that types the error as `ApiError`.
 *
 * All thrown values from `queryFn` are normalized through `normalizeApiError`
 * so components always receive an `ApiError`, never a raw AxiosError.
 */
export function useApiQuery<TData>(options: UseApiQueryOptions<TData>) {
  const { queryFn, ...rest } = options;

  return useQuery<TData, ApiError>({
    ...rest,
    queryFn: async () => {
      try {
        return await queryFn();
      } catch (err) {
        throw isApiError(err) ? err : normalizeApiError(err);
      }
    },
  });
}

// ---------------------------------------------------------------------------
// useApiMutation
// ---------------------------------------------------------------------------

type UseApiMutationOptions<TData, TVariables> = Omit<
  UseMutationOptions<TData, ApiError, TVariables>,
  "mutationFn"
> & {
  mutationFn: (variables: TVariables) => Promise<TData>;
};

/**
 * Wrapper over useMutation that types the error as `ApiError`.
 *
 * Use the `onError` callback to handle specific error codes:
 *   onError: (err) => {
 *     if (err.code === "conflict") { ... }
 *     if (err.hasFieldErrors) { setFormErrors(err.getFieldErrors()); }
 *   }
 */
export function useApiMutation<TData, TVariables = void>(
  options: UseApiMutationOptions<TData, TVariables>,
) {
  const { mutationFn, ...rest } = options;

  return useMutation<TData, ApiError, TVariables>({
    ...rest,
    mutationFn: async (variables) => {
      try {
        return await mutationFn(variables);
      } catch (err) {
        throw isApiError(err) ? err : normalizeApiError(err);
      }
    },
  });
}
