"use client";

import { RefreshCw } from "lucide-react";

import { StatusBadge } from "@/components/shared/status-badge";
import { Button } from "@/components/ui/button";
import { useSharedSystemHealth } from "@/features/system-health/system-health-context";
import { cn } from "@/lib/utils";
import type { SystemHealthState } from "@/types/api";

const HEADER_LABELS: Record<SystemHealthState, string> = {
  checking: "Checking API",
  healthy: "API Connected",
  degraded: "API Degraded",
  unavailable: "API Unavailable",
};

export function HealthIndicator() {
  const { health, state, isRefreshing, refresh } = useSharedSystemHealth();

  const statusText = HEADER_LABELS[state];
  const titleText = health?.detail
    ? `${statusText}: ${health.detail}`
    : statusText;

  return (
    <div
      className="flex items-center gap-1.5"
      aria-live="polite"
      title={titleText}
    >
      <StatusBadge state={state} label={statusText} />
      <Button
        type="button"
        variant="ghost"
        size="icon"
        onClick={() => void refresh()}
        disabled={isRefreshing}
        aria-label="Refresh backend health status"
        className="h-7 w-7 text-muted-foreground"
      >
        <RefreshCw
          className={cn("h-3.5 w-3.5", isRefreshing && "animate-spin")}
          aria-hidden="true"
        />
      </Button>
    </div>
  );
}
