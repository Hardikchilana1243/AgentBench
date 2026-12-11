import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { DashboardHealthOverview } from "@/features/system-health/dashboard-health-overview";
import { HealthIndicator } from "@/features/system-health/health-indicator";
import { SystemHealthProvider } from "@/features/system-health/system-health-context";
import { fetchBackendHealth } from "@/lib/api/health";

describe("fetchBackendHealth", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("maps 200 healthy response to healthy state", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            status: "healthy",
            service: "AgentBench AI",
            database: "connected",
          }),
          { status: 200 }
        )
      )
    );

    const result = await fetchBackendHealth();
    expect(result.state).toBe("healthy");
    expect(result.service).toBe("AgentBench AI");
    expect(result.database).toBe("connected");
    expect(result.statusCode).toBe(200);
  });

  it("maps 503 response to degraded state", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Database connection failed" }), {
          status: 503,
        })
      )
    );

    const result = await fetchBackendHealth();
    expect(result.state).toBe("degraded");
    expect(result.database).toBe("disconnected");
    expect(result.statusCode).toBe(503);
    expect(result.detail).toBe("Database connection failed");
  });

  it("maps network failure to unavailable state", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new TypeError("Failed to fetch"))
    );

    const result = await fetchBackendHealth();
    expect(result.state).toBe("unavailable");
    expect(result.service).toBeNull();
    expect(result.database).toBeNull();
  });
});

describe("SystemHealth UI integration", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders healthy state from backend and supports manual refresh", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            status: "healthy",
            service: "AgentBench AI",
            database: "connected",
          }),
          { status: 200 }
        )
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ detail: "Database connection failed" }), {
          status: 503,
        })
      );

    vi.stubGlobal("fetch", fetchMock);

    render(
      <SystemHealthProvider>
        <HealthIndicator />
        <DashboardHealthOverview />
      </SystemHealthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("API Connected")).toBeInTheDocument();
    });
    expect(screen.getByText("AgentBench AI")).toBeInTheDocument();
    expect(screen.getAllByText("Connected").length).toBeGreaterThanOrEqual(1);

    fireEvent.click(
      screen.getByRole("button", { name: /refresh backend health status/i })
    );

    await waitFor(() => {
      expect(screen.getByText("API Degraded")).toBeInTheDocument();
    });
    expect(screen.getAllByText("Disconnected").length).toBeGreaterThanOrEqual(1);
  });

  it("renders unavailable guidance when backend is unreachable", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new TypeError("Connection refused"))
    );

    render(
      <SystemHealthProvider>
        <HealthIndicator />
        <DashboardHealthOverview />
      </SystemHealthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("API Unavailable")).toBeInTheDocument();
    });
    expect(
      screen.getByText("Backend API is currently unavailable")
    ).toBeInTheDocument();
  });
});
