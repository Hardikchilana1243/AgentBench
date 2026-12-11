"use client";

import { useSyncExternalStore } from "react";
import { Database, RefreshCw, Server, WifiOff } from "lucide-react";

import { StatusBadge } from "@/components/shared/status-badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useSharedSystemHealth } from "@/features/system-health/system-health-context";
import { appConfig } from "@/lib/config";
import { cn } from "@/lib/utils";

const emptySubscribe = () => () => {};

function useIsClient(): boolean {
  return useSyncExternalStore(
    emptySubscribe,
    () => true,
    () => false
  );
}

function formatCheckedAt(isoTimestamp: string | undefined, isClient: boolean): string {
  if (!isoTimestamp) {
    return "Pending";
  }
  if (!isClient) {
    return isoTimestamp;
  }
  return new Date(isoTimestamp).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export function DashboardHealthOverview() {
  const { health, state, isRefreshing, refresh } = useSharedSystemHealth();
  const isClient = useIsClient();

  const databaseState =
    state === "checking"
      ? "checking"
      : health?.database === "connected"
        ? "healthy"
        : state === "degraded"
          ? "degraded"
          : "unavailable";

  const databaseLabel =
    state === "checking"
      ? "Checking"
      : health?.database === "connected"
        ? "Connected"
        : health?.database === "disconnected"
          ? "Disconnected"
          : "Unreachable";

  return (
    <section aria-labelledby="system-connectivity-heading" className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2
            id="system-connectivity-heading"
            className="text-sm font-semibold tracking-tight text-foreground"
          >
            Live System Connectivity
          </h2>
          <p className="text-xs text-muted-foreground">
            Backed by <code className="font-mono">GET /api/health</code> at{" "}
            <code className="font-mono">{appConfig.apiBaseUrl}</code>
          </p>
        </div>
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() => void refresh()}
          disabled={isRefreshing}
        >
          <RefreshCw
            className={cn("h-3.5 w-3.5", isRefreshing && "animate-spin")}
            aria-hidden="true"
          />
          <span>{isRefreshing ? "Checking..." : "Check Now"}</span>
        </Button>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="flex items-center gap-2">
              <Server className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
              <span>Backend API</span>
            </CardTitle>
            <StatusBadge state={state} />
          </CardHeader>
          <CardContent className="space-y-1">
            <p className="text-lg font-semibold tracking-tight">
              {health?.service ?? (state === "checking" ? "Probing service..." : "Unreachable")}
            </p>
            <CardDescription>
              {health?.statusCode !== null && health?.statusCode !== undefined
                ? `HTTP ${health.statusCode} response received`
                : state === "checking"
                  ? "Awaiting response from FastAPI"
                  : "No response from FastAPI server"}
            </CardDescription>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="flex items-center gap-2">
              <Database className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
              <span>PostgreSQL 17</span>
            </CardTitle>
            <StatusBadge state={databaseState} label={databaseLabel} />
          </CardHeader>
          <CardContent className="space-y-1">
            <p className="text-lg font-semibold tracking-tight capitalize">
              {databaseLabel}
            </p>
            <CardDescription>
              {state === "healthy"
                ? "Verified via SELECT 1 health check"
                : state === "degraded"
                  ? "FastAPI is online, but database probe failed"
                  : state === "checking"
                    ? "Waiting for database probe"
                    : "Cannot verify database while API is offline"}
            </CardDescription>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle>Health Probe Status</CardTitle>
            <span className="font-mono text-xs tabular-nums text-muted-foreground">
              {formatCheckedAt(health?.checkedAt, isClient)}
            </span>
          </CardHeader>
          <CardContent className="space-y-1">
            <p className="text-sm font-medium text-foreground">
              {health?.detail ?? "Initializing health check..."}
            </p>
            <CardDescription>
              Polls every {Math.round(appConfig.healthPollIntervalMs / 1000)}s while tab is active.
            </CardDescription>
          </CardContent>
        </Card>
      </div>

      {state === "unavailable" || state === "degraded" ? (
        <div
          role="status"
          className="flex items-start gap-3 rounded-lg border border-border bg-muted/50 p-4 text-sm"
        >
          <WifiOff
            className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground"
            aria-hidden="true"
          />
          <div className="space-y-1">
            <p className="font-medium text-foreground">
              {state === "degraded"
                ? "Backend reported a degraded database state"
                : "Backend API is currently unavailable"}
            </p>
            <p className="text-xs text-muted-foreground">
              {state === "degraded"
                ? "Verify that PostgreSQL is running (`docker compose up -d db`) and credentials in `.env` are valid."
                : `Ensure FastAPI is running at ${appConfig.apiBaseUrl} (\`uvicorn app.main:app --reload\`) and CORS allows this origin.`}
            </p>
          </div>
        </div>
      ) : null}
    </section>
  );
}
