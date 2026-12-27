/**
 * @/components/ux — shared UX component barrel export.
 *
 * Reusable, presentation-only layout and experience components.
 * All components here are design-system-level — they own only
 * visual presentation, no data fetching or business logic.
 */

export { PageHeader }   from "./PageHeader";
export { StatCard }     from "./StatCard";
export { SectionHeader } from "./SectionHeader";
export { MotionWrapper } from "./MotionWrapper";
export { EmptyState }   from "./EmptyState";
export { InfoPanel }    from "./InfoPanel";

export type { PageHeaderProps }    from "./PageHeader";
export type { StatCardProps, StatCardTrend } from "./StatCard";
export type { SectionHeaderProps } from "./SectionHeader";
export type { MotionWrapperProps } from "./MotionWrapper";
export type { EmptyStateProps }    from "./EmptyState";
export type { InfoPanelProps, InfoPanelItem } from "./InfoPanel";
