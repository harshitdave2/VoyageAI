"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Card } from "@/components/common/Card";
import { Button } from "@/components/ui";
import type { TripResponse, TripStatus } from "@/lib/types";
import { ROUTES, buildTripPath } from "@/routes";

// Import Dialogs
import { DeleteDialog } from "./DeleteDialog";
import { ArchiveDialog } from "./ArchiveDialog";
import { DuplicateDialog } from "./DuplicateDialog";
import { CancelGenerationDialog } from "./CancelGenerationDialog";
import { RetryGenerationDialog } from "./RetryGenerationDialog";

// ---------------------------------------------------------------------------
// Action configuration — centralized status → action map
// ---------------------------------------------------------------------------

type ActionId =
  | "generate"
  | "edit"
  | "duplicate"
  | "archive"
  | "delete"
  | "cancel"
  | "retry"
  | "view_itinerary";

interface ActionConfig {
  id: ActionId;
  label: string;
  variant: "primary" | "secondary" | "danger" | "ghost";
  /** If true, clicking opens a confirmation dialog rather than navigating. */
  requiresConfirmation?: boolean;
}

/**
 * Centralized status → action config.
 * This is the single source of truth for what buttons appear on each status.
 * Components must NOT hardcode conditionals — they should iterate this map.
 */
const STATUS_ACTION_CONFIG: Record<TripStatus, ActionConfig[]> = {
  pending: [
    { id: "generate", label: "Start Generation", variant: "primary" },
    { id: "edit", label: "Edit Trip", variant: "secondary" },
    { id: "delete", label: "Delete", variant: "danger", requiresConfirmation: true },
  ],
  generating: [
    { id: "cancel", label: "Cancel Generation", variant: "danger", requiresConfirmation: true },
  ],
  completed: [
    { id: "view_itinerary", label: "View Itinerary", variant: "primary" },
    { id: "duplicate", label: "Duplicate Trip", variant: "secondary", requiresConfirmation: true },
    { id: "archive", label: "Archive", variant: "secondary", requiresConfirmation: true },
    { id: "delete", label: "Delete", variant: "danger", requiresConfirmation: true },
  ],
  failed: [
    { id: "retry", label: "Retry Generation", variant: "primary", requiresConfirmation: true },
    { id: "edit", label: "Edit Trip", variant: "secondary" },
    { id: "delete", label: "Delete", variant: "danger", requiresConfirmation: true },
  ],
  archived: [
    { id: "duplicate", label: "Duplicate Trip", variant: "primary", requiresConfirmation: true },
    { id: "delete", label: "Delete", variant: "danger", requiresConfirmation: true },
  ],
};

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

export interface TripActionsProps {
  trip: TripResponse;
  onDelete: () => Promise<void>;
  onArchive: () => Promise<void>;
  onDuplicate: () => Promise<void>;
  onCancelGeneration: () => Promise<void>;
  onRetryGeneration?: () => Promise<void>;
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export function TripActions({
  trip,
  onDelete,
  onArchive,
  onDuplicate,
  onCancelGeneration,
  onRetryGeneration,
}: TripActionsProps) {
  const router = useRouter();

  // Single dialog state — only one dialog open at a time
  const [activeDialog, setActiveDialog] = useState<ActionId | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);

  const actions = STATUS_ACTION_CONFIG[trip.status] ?? [];

  // ---------------------------------------------------------------------------
  // Handlers
  // ---------------------------------------------------------------------------

  const handleActionClick = (action: ActionConfig) => {
    if (action.requiresConfirmation) {
      setActiveDialog(action.id);
      return;
    }

    // Direct navigation actions (no confirmation needed)
    switch (action.id) {
      case "generate":
        router.push(`/trips/${trip.id}/generate`);
        break;
      case "view_itinerary":
        if (trip.itinerary_id) router.push(`/trips/${trip.id}/itinerary/${trip.itinerary_id}`);
        break;
      case "edit":
        // Phase 9L: redirect to dashboard until edit wizard is implemented
        router.push(ROUTES.DASHBOARD);
        break;
      default:
        break;
    }
  };

  /** Wraps an async action: sets isProcessing, then closes dialog on success. */
  const wrapAction = async (actionFn: () => Promise<void>) => {
    setIsProcessing(true);
    try {
      await actionFn();
      setActiveDialog(null);
    } catch {
      // Errors are surfaced via toast in the parent page — no duplicate handling here
    } finally {
      setIsProcessing(false);
    }
  };

  const closeDialog = () => {
    if (!isProcessing) setActiveDialog(null);
  };

  // ---------------------------------------------------------------------------
  // Render
  // ---------------------------------------------------------------------------

  return (
    <>
      <Card>
        <Card.Body>
          <h2 className="text-lg font-semibold text-slate-100 mb-4">Actions</h2>
          <div className="flex flex-col gap-3">
            {actions.map((action) => (
              <Button
                key={action.id}
                id={`trip-action-${action.id}`}
                variant={action.variant}
                disabled={action.id === "edit" || action.id === "archive" || action.id === "cancel" || (action.id === "view_itinerary" && !trip.itinerary_id)}
                fullWidth
                onClick={() => handleActionClick(action)}
              >
                {action.label}
              </Button>
            ))}
          </div>
        </Card.Body>
      </Card>

      {/* Confirmation Dialogs — rendered outside the card to avoid z-index issues */}

      <DeleteDialog
        isOpen={activeDialog === "delete"}
        isDeleting={isProcessing}
        tripName={`Trip to ${trip.destination_city}`}
        onClose={closeDialog}
        onConfirm={() => wrapAction(onDelete)}
      />

      <ArchiveDialog
        isOpen={activeDialog === "archive"}
        isArchiving={isProcessing}
        disabled={true} // Backend does not support archive endpoint yet
        onClose={closeDialog}
        onConfirm={() => wrapAction(onArchive)}
      />

      <DuplicateDialog
        isOpen={activeDialog === "duplicate"}
        isDuplicating={isProcessing}
        tripName={`Trip to ${trip.destination_city}`}
        onClose={closeDialog}
        onConfirm={() => wrapAction(onDuplicate)}
      />

      <CancelGenerationDialog
        isOpen={activeDialog === "cancel"}
        isCanceling={isProcessing}
        disabled={false} // Backend supports cancel via generation stream abort
        onClose={closeDialog}
        onConfirm={() => wrapAction(onCancelGeneration)}
      />

      <RetryGenerationDialog
        isOpen={activeDialog === "retry"}
        isRetrying={isProcessing}
        onClose={closeDialog}
        onConfirm={() =>
          wrapAction(onRetryGeneration ?? (() => Promise.resolve()))
        }
      />
    </>
  );
}
