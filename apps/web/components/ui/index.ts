/**
 * components/ui/index.ts — barrel export for all branded UI components.
 *
 * Import from here:
 *   import { Button, Skeleton, Switch } from "@/components/ui";
 */

// Primitives
export { Button, type ButtonProps }             from "./Button";
export { Textarea, type TextareaProps }         from "./Textarea";
export { PasswordInput, type PasswordInputProps } from "./PasswordInput";
export { SearchInput, type SearchInputProps }   from "./SearchInput";
export { Select, type SelectProps, type SelectOption } from "./Select";
export { MultiSelect, type MultiSelectProps, type MultiSelectOption } from "./MultiSelect";
export { Checkbox, type CheckboxProps }         from "./Checkbox";
export { RadioGroup, type RadioGroupProps, type RadioOption } from "./RadioGroup";
export { Switch, type SwitchProps }             from "./Switch";

// Display
export { Skeleton, SkeletonText, SkeletonAvatar, type SkeletonProps, type SkeletonTextProps, type SkeletonAvatarProps } from "./Skeleton";
export { EmptyState, type EmptyStateProps }     from "./EmptyState";

// Loading skeletons
export { CardSkeleton, type CardSkeletonProps } from "./CardSkeleton";
export { PageSkeleton }                         from "./PageSkeleton";
export { WizardSkeleton }                       from "./WizardSkeleton";

// Error states
export { ErrorState, type ErrorStateProps }           from "./ErrorState";
export { RetryState, type RetryStateProps }           from "./ErrorState";
export { NotFoundState, type NotFoundStateProps }     from "./ErrorState";

// Notifications
export { Toaster }                              from "./Toaster";
