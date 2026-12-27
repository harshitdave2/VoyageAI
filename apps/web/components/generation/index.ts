/**
 * components/generation/index.ts — barrel export.
 *
 * Single import point for all generation-related UI components.
 *
 * Usage:
 *   import {
 *     GenerationHeader,
 *     TripSummaryCard,
 *     ProgressPanel,
 *     GenerationTimeline,
 *     DayStreamCard,
 *     ExplanationPanel,
 *     CompletionBanner,
 *     GenerationError,
 *     GenerationSkeleton,
 *     CancelDialog,
 *   } from "@/components/generation";
 */

export { GenerationHeader }   from "./GenerationHeader";
export type { GenerationHeaderProps }  from "./GenerationHeader";

export { TripSummaryCard }    from "./TripSummaryCard";
export type { TripSummaryCardProps }   from "./TripSummaryCard";

export { ProgressPanel }      from "./ProgressPanel";
export type { ProgressPanelProps }     from "./ProgressPanel";

export { GenerationTimeline } from "./GenerationTimeline";
export type { GenerationTimelineProps } from "./GenerationTimeline";

export { TimelineItem }       from "./TimelineItem";
export type { TimelineItemProps, TimelineItemStatus } from "./TimelineItem";

export { DayStreamCard }      from "./DayStreamCard";
export type { DayStreamCardProps }     from "./DayStreamCard";

export { ExplanationPanel }   from "./ExplanationPanel";
export type { ExplanationPanelProps }  from "./ExplanationPanel";

export { CompletionBanner }   from "./CompletionBanner";
export type { CompletionBannerProps }  from "./CompletionBanner";

export { GenerationError }    from "./GenerationError";
export type { GenerationErrorProps }   from "./GenerationError";

export { GenerationSkeleton } from "./GenerationSkeleton";

export { CancelDialog }       from "./CancelDialog";
export type { CancelDialogProps }      from "./CancelDialog";
