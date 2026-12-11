import { ApiClientError, apiClient, type ApiRequestOptions } from "@/lib/api/client";
import type { HealthCheckResult, HealthResponse } from "@/types/api";

export async function fetchBackendHealth(
  options: Omit<ApiRequestOptions, "method" | "body"> = {}
): Promise<HealthCheckResult> {
  const checkedAt = new Date().toISOString();

  try {
    const data = await apiClient.get<HealthResponse>("/api/health", options);
    const isHealthy =
      data !== null &&
      typeof data === "object" &&
      data.status === "healthy" &&
      data.database === "connected";

    return {
      state: isHealthy ? "healthy" : "degraded",
      service: typeof data?.service === "string" ? data.service : null,
      database: typeof data?.database === "string" ? data.database : null,
      statusCode: 200,
      detail: isHealthy
        ? "API and PostgreSQL connection verified"
        : "Backend responded with an unexpected health payload",
      checkedAt,
    };
  } catch (error) {
    if (error instanceof ApiClientError) {
      if (error.code === "ABORTED") {
        throw error;
      }

      if (error.code === "HTTP_ERROR") {
        return {
          state: "degraded",
          service: "AgentBench AI",
          database: "disconnected",
          statusCode: error.status,
          detail: error.detail ?? error.message,
          checkedAt,
        };
      }

      return {
        state: "unavailable",
        service: null,
        database: null,
        statusCode: error.status,
        detail: error.message,
        checkedAt,
      };
    }

    return {
      state: "unavailable",
      service: null,
      database: null,
      statusCode: null,
      detail: "Unexpected error while checking backend health",
      checkedAt,
    };
  }
}
