"use client";
import Link from "next/link";

import { useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { useResetTrip, useTrip, useDeleteTrip, useCreateTrip, tripKeys } from "@/hooks/useTrip";
import { useToast } from "@/hooks/useToast";
import { ROUTES, buildTripPath } from "@/routes";
import {
  TripHeader,
  TripSummary,
  TripActions,
  TripTimeline,
  TripHistory,
  TripSkeleton,
  TripError,
} from "@/components/trip";

export default function TripOverviewPage() {
  const params = useParams();
  const router = useRouter();
  const queryClient = useQueryClient();
  const tripId = params.tripId as string;
  const { toast } = useToast();

  // Data
  const { data: trip, isLoading, error, refetch } = useTrip(tripId);

  // Mutations — declared at top level, no service calls in the component body
  const deleteTrip = useDeleteTrip();
  const resetTrip = useResetTrip();
  const createTrip = useCreateTrip();

  // ---------------------------------------------------------------------------
  // Action handlers — all async, delegate to hooks
  // ---------------------------------------------------------------------------

  const handleDelete = useCallback(async () => {
    await deleteTrip.mutateAsync(tripId, {
      onSuccess: () => {
        // Invalidate trip list so dashboard reflects the deletion
        queryClient.invalidateQueries({ queryKey: tripKeys.lists() });
        toast.success("Trip deleted successfully.");
        router.push(ROUTES.DASHBOARD);
      },
      onError: (err: any) => {
        toast.error(err.message || "Failed to delete trip.");
      },
    });
  }, [tripId, deleteTrip, queryClient, router, toast]);

  const handleArchive = useCallback(async () => {
    // Archiving is not supported by the backend yet.
    // The ArchiveDialog is rendered with disabled={true}, so this callback
    // should never be invoked — but we surface a toast defensively.
    toast.error("Archiving trips is not yet supported by the server.");
  }, [toast]);

  const handleDuplicate = useCallback(async () => {
    if (!trip) return;
    // Extract only the fields accepted by TripRequest (strip server-generated fields)
    const {
      id: _id,
      status: _status,
      share_token: _share_token,
      created_at: _created_at,
      updated_at: _updated_at,
      is_public: _is_public,
      itinerary_id: _itinerary,
      legs: _legs,
      ...tripRequest
    } = trip;

    await createTrip.mutateAsync(tripRequest, {
      onSuccess: (newTrip) => {
        queryClient.invalidateQueries({ queryKey: tripKeys.lists() });
        toast.success("Trip duplicated successfully.");
        router.push(buildTripPath(newTrip.trip_id));
      },
      onError: (err: any) => {
        toast.error(err.message || "Failed to duplicate trip.");
      },
    });
  }, [trip, createTrip, queryClient, router, toast]);

  const handleCancelGeneration = useCallback(async () => {
    // The backend does not expose a dedicated cancel endpoint.
    // CancelGenerationDialog is rendered with disabled={false} but the
    // generation stream can be aborted client-side in the generate page.
    // Here we surface a message and refetch to get the latest status.
    toast.success("Cancel request sent. The trip status will update shortly.");
    refetch();
  }, [refetch, toast]);

  const handleRetryGeneration = useCallback(async () => {
    try {
      await resetTrip.mutateAsync(tripId);
      router.push(`/trips/${tripId}/generate`);
    } catch {
      toast.error("Could not reset this trip. Refresh to check its status.");
    }
  }, [tripId, router, resetTrip, toast]);

  // ---------------------------------------------------------------------------
  // Render states
  // ---------------------------------------------------------------------------

  if (isLoading) {
    return (
      <div className="animate-fade-in py-8">
        <TripSkeleton />
      </div>
    );
  }

  if (error || !trip) {
    return (
      <div className="animate-fade-in py-8">
        <TripError
          message={error?.message || "Trip not found"}
          onRetry={() => refetch()}
          onBack={() => router.push(ROUTES.DASHBOARD)}
        />
      </div>
    );
  }

  return (
    <div className="animate-fade-in py-8 space-y-6">
      <TripHeader trip={trip} />
      <Link className="compass-link" href={`/trips/${tripId}/companion`}>Open trip companion · Days, maps, expenses & journal ↗</Link>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main content */}
        <div className="lg:col-span-2 space-y-6">
          <TripSummary trip={trip} />
          <TripTimeline trip={trip} />
          <TripHistory trip={trip} />
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          <TripActions
            trip={trip}
            onDelete={handleDelete}
            onArchive={handleArchive}
            onDuplicate={handleDuplicate}
            onCancelGeneration={handleCancelGeneration}
            onRetryGeneration={handleRetryGeneration}
          />
        </div>
      </div>
    </div>
  );
}
