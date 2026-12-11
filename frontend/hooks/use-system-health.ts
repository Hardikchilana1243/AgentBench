"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { ApiClientError } from "@/lib/api/client";
import { fetchBackendHealth } from "@/lib/api/health";
import { appConfig } from "@/lib/config";
import type { HealthCheckResult, SystemHealthState } from "@/types/api";

export interface UseSystemHealthReturn {
  health: HealthCheckResult | null;
  state: SystemHealthState;
  isRefreshing: boolean;
  refresh: () => Promise<void>;
}

export function useSystemHealth(
  pollIntervalMs: number = appConfig.healthPollIntervalMs
): UseSystemHealthReturn {
  const [health, setHealth] = useState<HealthCheckResult | null>(null);
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);
  const activeControllerRef = useRef<AbortController | null>(null);
  const isMountedRef = useRef<boolean>(true);

  const executeProbe = useCallback(async (signal: AbortSignal) => {
    try {
      const result = await fetchBackendHealth({ signal });
      if (!isMountedRef.current || signal.aborted) {
        return;
      }
      setHealth(result);
    } catch (error) {
      if (error instanceof ApiClientError && error.code === "ABORTED") {
        return;
      }
    } finally {
      if (isMountedRef.current && activeControllerRef.current?.signal === signal) {
        setIsRefreshing(false);
      }
    }
  }, []);

  const refresh = useCallback(async () => {
    activeControllerRef.current?.abort();
    const controller = new AbortController();
    activeControllerRef.current = controller;
    setIsRefreshing(true);
    await executeProbe(controller.signal);
  }, [executeProbe]);

  useEffect(() => {
    isMountedRef.current = true;

    const startProbe = () => {
      activeControllerRef.current?.abort();
      const controller = new AbortController();
      activeControllerRef.current = controller;
      void executeProbe(controller.signal);
    };

    startProbe();

    const intervalId = setInterval(() => {
      if (typeof document !== "undefined" && document.visibilityState === "hidden") {
        return;
      }
      startProbe();
    }, pollIntervalMs);

    return () => {
      isMountedRef.current = false;
      clearInterval(intervalId);
      activeControllerRef.current?.abort();
    };
  }, [executeProbe, pollIntervalMs]);

  const state: SystemHealthState = health === null ? "checking" : health.state;

  return {
    health,
    state,
    isRefreshing,
    refresh,
  };
}
