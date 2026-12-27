"use client";

import { type ReactNode } from "react";
import { Card } from "@/components/common/Card";

export interface ProfileCardProps {
  title: string;
  subtitle?: string;
  children: ReactNode;
  className?: string;
}

export function ProfileCard({ title, subtitle, children, className }: ProfileCardProps) {
  return (
    <Card padding="md" className={className}>
      <Card.Header title={title} subtitle={subtitle} />
      <div className="mt-4">{children}</div>
    </Card>
  );
}
