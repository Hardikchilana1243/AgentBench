import * as React from "react";

import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { SystemHealthState } from "@/types/api";

const STATUS_META: Record<
  SystemHealthState,
  {
    label: string;
    variant: "secondary" | "success" | "warning" | "destructive";
    dotClass: string;
  }
> = {
  checking: {
    label: "Checking",
    variant: "secondary",
    dotClass: "bg-muted-foreground animate-pulse",
  },
  healthy: {
    label: "Healthy",
    variant: "success",
    dotClass: "bg-emerald-500",
  },
  degraded: {
    label: "Degraded",
    variant: "warning",
    dotClass: "bg-amber-500",
  },
  unavailable: {
    label: "Unavailable",
    variant: "destructive",
    dotClass: "bg-red-500",
  },
};

export function StatusBadge({
  state,
  label,
  className,
}: {
  state: SystemHealthState;
  label?: string;
  className?: string;
}) {
  const meta = STATUS_META[state];
  return (
    <Badge variant={meta.variant} className={cn("font-medium", className)}>
      <span className={cn("h-1.5 w-1.5 rounded-full", meta.dotClass)} aria-hidden="true" />
      <span>{label ?? meta.label}</span>
    </Badge>
  );
}
