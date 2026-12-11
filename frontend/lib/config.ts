const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";

function normalizeBaseUrl(rawUrl: string | undefined): string {
  const candidate = rawUrl?.trim() || DEFAULT_API_BASE_URL;
  return candidate.replace(/\/+$/, "");
}

export const appConfig = {
  appName: "AgentBench AI",
  appSubtitle: "Enterprise AI Agent Evaluation & RL Platform",
  apiBaseUrl: normalizeBaseUrl(process.env.NEXT_PUBLIC_API_BASE_URL),
  defaultRequestTimeoutMs: 5_000,
  healthPollIntervalMs: 30_000,
} as const;
