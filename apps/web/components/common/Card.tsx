/**
 * Card — surface container component.
 *
 * Phase 9C: Extended with glass/ghost/elevated variants, interactive prop,
 * and compound Card.Header / Card.Footer sub-components.
 *
 * Usage:
 *   <Card>Basic card</Card>
 *   <Card variant="glass" interactive onClick={…}>Clickable glass card</Card>
 *   <Card variant="elevated">
 *     <Card.Header title="Trip to Goa" subtitle="4 nights" />
 *     <Card.Body>…content…</Card.Body>
 *     <Card.Footer>
 *       <Button>Edit</Button>
 *     </Card.Footer>
 *   </Card>
 */

"use client";

import { type ReactNode, type ElementType } from "react";
import { cn } from "@/lib/utils/cn";

// ---------------------------------------------------------------------------
// Variant maps
// ---------------------------------------------------------------------------

const variantClasses = {
  default:  "bg-surface-900 border border-white/5",
  glass:    "glass-card",
  ghost:    "bg-transparent border border-white/5",
  elevated: "bg-surface-800 border border-white/5 shadow-elevation-2",
} as const;

const paddingClasses = {
  none: "",
  sm:   "p-4",
  md:   "p-6",
  lg:   "p-8",
} as const;

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------

export interface CardProps {
  children: ReactNode;
  variant?: keyof typeof variantClasses;
  padding?: keyof typeof paddingClasses;
  /** Adds hover/active interaction styles + cursor-pointer. */
  interactive?: boolean;
  /** @deprecated Use variant="glass" — kept for backward compat */
  bordered?: boolean;
  as?: ElementType;
  className?: string;
  onClick?: () => void;
}

// ---------------------------------------------------------------------------
// Root Card component
// ---------------------------------------------------------------------------

export function Card({
  children,
  variant = "default",
  padding = "md",
  interactive = false,
  bordered,      // legacy
  as: Tag = "div",
  className,
  onClick,
}: CardProps) {
  // Legacy: if bordered=false was passed, use ghost variant
  const resolvedVariant = bordered === false ? "ghost" : variant;

  return (
    <Tag
      onClick={onClick}
      role={interactive && onClick ? "button" : undefined}
      tabIndex={interactive && onClick ? 0 : undefined}
      onKeyDown={
        interactive && onClick
          ? (e: React.KeyboardEvent) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                onClick();
              }
            }
          : undefined
      }
      className={cn(
        "rounded-2xl",
        variantClasses[resolvedVariant],
        paddingClasses[padding],
        interactive && [
          "cursor-pointer transition-all duration-150",
          "hover:border-white/10 hover:shadow-elevation-2",
          "active:scale-[0.99] active:shadow-elevation-1",
        ],
        className,
      )}
    >
      {children}
    </Tag>
  );
}

// ---------------------------------------------------------------------------
// Compound sub-components
// ---------------------------------------------------------------------------

interface CardHeaderProps {
  title: string;
  subtitle?: string;
  action?: ReactNode;
  className?: string;
}

function CardHeader({ title, subtitle, action, className }: CardHeaderProps) {
  return (
    <div className={cn("flex items-start justify-between gap-4 pb-4", className)}>
      <div className="min-w-0">
        <h2 className="truncate text-base font-semibold text-slate-100">{title}</h2>
        {subtitle && (
          <p className="mt-0.5 truncate text-sm text-slate-400">{subtitle}</p>
        )}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}

interface CardBodyProps {
  children: ReactNode;
  className?: string;
}

function CardBody({ children, className }: CardBodyProps) {
  return <div className={cn("", className)}>{children}</div>;
}

interface CardFooterProps {
  children: ReactNode;
  className?: string;
}

function CardFooter({ children, className }: CardFooterProps) {
  return (
    <div
      className={cn(
        "mt-4 flex items-center justify-end gap-2 border-t border-white/5 pt-4",
        className,
      )}
    >
      {children}
    </div>
  );
}

// Attach as static properties
Card.Header = CardHeader;
Card.Body   = CardBody;
Card.Footer = CardFooter;
