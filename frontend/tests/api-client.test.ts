import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiClientError, apiClient } from "@/lib/api/client";

describe("apiClient", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.useRealTimers();
  });

  it("performs typed GET requests with normalized base URL", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      })
    );
    vi.stubGlobal("fetch", fetchMock);

    const data = await apiClient.get<{ ok: boolean }>("/api/health", {
      baseUrl: "http://127.0.0.1:8000/",
    });

    expect(data).toEqual({ ok: true });
    expect(fetchMock).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/health",
      expect.objectContaining({
        method: "GET",
        cache: "no-store",
      })
    );
  });

  it("extracts FastAPI detail message on HTTP error responses", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Database connection failed" }), {
          status: 503,
          headers: { "Content-Type": "application/json" },
        })
      )
    );

    await expect(apiClient.get("/api/health")).rejects.toMatchObject({
      name: "ApiClientError",
      code: "HTTP_ERROR",
      status: 503,
      detail: "Database connection failed",
    });
  });

  it("raises PARSE_ERROR on malformed JSON responses", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response("not-json", {
          status: 200,
          headers: { "Content-Type": "text/plain" },
        })
      )
    );

    await expect(apiClient.get("/api/health")).rejects.toMatchObject({
      code: "PARSE_ERROR",
      status: 200,
    });
  });

  it("raises NETWORK_ERROR when fetch rejects", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new TypeError("Failed to fetch"))
    );

    await expect(apiClient.get("/api/health")).rejects.toMatchObject({
      code: "NETWORK_ERROR",
      status: null,
    });
  });

  it("aborts with TIMEOUT when request exceeds timeoutMs", async () => {
    vi.useFakeTimers();

    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((_url: string, init?: RequestInit) => {
        return new Promise((_resolve, reject) => {
          init?.signal?.addEventListener("abort", () => {
            reject(new DOMException("Aborted", "AbortError"));
          });
        });
      })
    );

    const pending = apiClient.get("/api/health", { timeoutMs: 100 });
    const assertion = expect(pending).rejects.toMatchObject({
      code: "TIMEOUT",
    });

    await vi.advanceTimersByTimeAsync(150);
    await assertion;
  });

  it("aborts with ABORTED when caller signal cancels", async () => {
    const controller = new AbortController();
    controller.abort();

    await expect(
      apiClient.get("/api/health", { signal: controller.signal })
    ).rejects.toBeInstanceOf(ApiClientError);

    await expect(
      apiClient.get("/api/health", { signal: controller.signal })
    ).rejects.toMatchObject({
      code: "ABORTED",
    });
  });
});
