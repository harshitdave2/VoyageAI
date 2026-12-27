/**
 * MotionWrapper — entrance animation wrapper.
 *
 * Applies a smooth fade + slide-up entrance animation to its children.
 * Respects `prefers-reduced-motion` — reduced motion users see an instant
 * opacity transition instead of the slide.
 *
 * Uses CSS animation classes defined in globals.css.
 *
 * Usage:
 *   <MotionWrapper delay="100">
 *     <MyCard />
 *   </MotionWrapper>
 *
 *   // Staggered list:
 *   {items.map((item, i) => (
 *     <MotionWrapper key={item.id} delay={i * 50}>
 *       <ItemCard item={item} />
 *     </MotionWrapper>
 *   ))}
 */

import type { ReactNode, CSSProperties } from "react";
import { cn } from "@/lib/utils/cn";

export interface MotionWrapperProps {
  children: ReactNode;
  /** Animation delay in milliseconds (for staggered lists). Default: 0 */
  delay?: number;
  /** Override the default animation class */
  animation?: "fade-in" | "slide-up" | "scale-in";
  className?: string;
}

export function MotionWrapper({
  children,
  delay = 0,
  animation = "fade-in",
  className,
}: MotionWrapperProps) {
  const style: CSSProperties = delay > 0 ? { animationDelay: `${delay}ms` } : {};

  const animClass = {
    "fade-in":  "animate-fade-in",
    "slide-up": "animate-slide-up",
    "scale-in": "animate-scale-in",
  }[animation];

  return (
    <div
      className={cn(animClass, "motion-safe:fill-mode-both", className)}
      style={style}
    >
      {children}
    </div>
  );
}
