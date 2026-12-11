import { appConfig } from "@/lib/config";
import type { ApiErrorBody } from "@/types/api";

export type ApiErrorCode =
  | "ABORTED"
  | "TIMEOUT"
  | "NETWORK_ERROR"
  | "HTTP_ERROR"
  | "PARSE_ERROR";

export class ApiClientError extends Error {
  readonly code: ApiErrorCode;
  readonly status: number | null;
  readonly detail: string | null;

  constructor(params: {
    message: string;
    code: ApiErrorCode;
    status?: number | null;
    detail?: string | null;
    cause?: unknown;
  }) {
    super(params.message, { cause: params.cause });
    this.name = "ApiClientError";
    this.code = params.code;
    this.status = params.status ?? null;
    this.detail = params.detail ?? null;
  }
}

export type HttpMethod = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

export interface ApiRequestOptions {
  method?: HttpMethod;
  body?: unknown;
  headers?: HeadersInit;
  signal?: AbortSignal;
  timeoutMs?: number;
  baseUrl?: string;
  cache?: RequestCache;
}

function buildUrl(path: string, baseUrl: string): string {
  const normalizedBase = baseUrl.replace(/\/+$/, "");
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${normalizedBase}${normalizedPath}`;
}

async function parseJsonSafely(response: Response): Promise<unknown> {
  const rawText = await response.text();
  if (!rawText) {
    return null;
  }
  try {
    return JSON.parse(rawText) as unknown;
  } catch (error) {
    throw new ApiClientError({
      message: `Invalid JSON response from server (HTTP ${response.status})`,
      code: "PARSE_ERROR",
      status: response.status,
      cause: error,
    });
  }
}

function extractErrorDetail(payload: unknown): string | null {
  if (
    payload !== null &&
    typeof payload === "object" &&
    "detail" in payload &&
    typeof (payload as ApiErrorBody).detail === "string"
  ) {
    return (payload as ApiErrorBody).detail ?? null;
  }
  return null;
}

export async function apiRequest<TResponse>(
  path: string,
  options: ApiRequestOptions = {}
): Promise<TResponse> {
  const {
    method = "GET",
    body,
    headers,
    signal: callerSignal,
    timeoutMs = appConfig.defaultRequestTimeoutMs,
    baseUrl = appConfig.apiBaseUrl,
    cache = "no-store",
  } = options;

  if (callerSignal?.aborted) {
    throw new ApiClientError({
      message: "Request was cancelled",
      code: "ABORTED",
    });
  }

  const controller = new AbortController();
  let timedOut = false;

  const onCallerAbort = () => {
    controller.abort();
  };
  callerSignal?.addEventListener("abort", onCallerAbort, { once: true });

  const timeoutId = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);

  const requestHeaders = new Headers(headers);
  requestHeaders.set("Accept", "application/json");
  let serializedBody: string | undefined;

  if (body !== undefined) {
    requestHeaders.set("Content-Type", "application/json");
    serializedBody = JSON.stringify(body);
  }

  try {
    const response = await fetch(buildUrl(path, baseUrl), {
      method,
      headers: requestHeaders,
      body: serializedBody,
      signal: controller.signal,
      cache,
    });

    const parsedBody = await parseJsonSafely(response);

    if (!response.ok) {
      const detail = extractErrorDetail(parsedBody);
      throw new ApiClientError({
        message: detail ?? `Request failed with HTTP ${response.status}`,
        code: "HTTP_ERROR",
        status: response.status,
        detail,
      });
    }

    return parsedBody as TResponse;
  } catch (error) {
    if (error instanceof ApiClientError) {
      throw error;
    }

    if (timedOut) {
      throw new ApiClientError({
        message: `Request timed out after ${timeoutMs}ms`,
        code: "TIMEOUT",
        cause: error,
      });
    }

    if (callerSignal?.aborted || (error instanceof DOMException && error.name === "AbortError")) {
      throw new ApiClientError({
        message: "Request was cancelled",
        code: "ABORTED",
        cause: error,
      });
    }

    throw new ApiClientError({
      message: "Unable to reach backend API",
      code: "NETWORK_ERROR",
      cause: error,
    });
  } finally {
    clearTimeout(timeoutId);
    callerSignal?.removeEventListener("abort", onCallerAbort);
  }
}

export const apiClient = {
  get: <TResponse>(path: string, options?: Omit<ApiRequestOptions, "method" | "body">) =>
    apiRequest<TResponse>(path, { ...options, method: "GET" }),

  post: <TResponse>(
    path: string,
    body?: unknown,
    options?: Omit<ApiRequestOptions, "method" | "body">
  ) => apiRequest<TResponse>(path, { ...options, method: "POST", body }),

  put: <TResponse>(
    path: string,
    body?: unknown,
    options?: Omit<ApiRequestOptions, "method" | "body">
  ) => apiRequest<TResponse>(path, { ...options, method: "PUT", body }),

  patch: <TResponse>(
    path: string,
    body?: unknown,
    options?: Omit<ApiRequestOptions, "method" | "body">
  ) => apiRequest<TResponse>(path, { ...options, method: "PATCH", body }),

  delete: <TResponse>(
    path: string,
    options?: Omit<ApiRequestOptions, "method" | "body">
  ) => apiRequest<TResponse>(path, { ...options, method: "DELETE" }),
};
