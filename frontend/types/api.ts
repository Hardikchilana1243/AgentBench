export interface HealthResponse {
  status: string;
  service: string;
  database: string;
}

export interface ApiErrorBody {
  detail?: string;
}

export type SystemHealthState =
  | "checking"
  | "healthy"
  | "degraded"
  | "unavailable";

export interface HealthCheckResult {
  state: Exclude<SystemHealthState, "checking">;
  service: string | null;
  database: string | null;
  statusCode: number | null;
  detail: string | null;
  checkedAt: string;
}
