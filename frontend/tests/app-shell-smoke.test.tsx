import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import DashboardPage from "@/app/page";
import { AppShell } from "@/components/layout/app-shell";

const setThemeMock = vi.fn();

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
}));

vi.mock("next-themes", () => ({
  useTheme: () => ({
    theme: "system",
    resolvedTheme: "light",
    setTheme: setThemeMock,
  }),
}));

describe("AppShell and Dashboard smoke test", () => {
  beforeEach(() => {
    setThemeMock.mockReset();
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
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders shell navigation, breadcrumbs, live health, and dashboard empty states", async () => {
    render(
      <AppShell>
        <DashboardPage />
      </AppShell>
    );

    expect(
      screen.getByRole("heading", { name: "AgentBench AI Control Plane" })
    ).toBeInTheDocument();

    expect(screen.getByRole("link", { name: "Environments" })).toHaveAttribute(
      "href",
      "/environments"
    );
    expect(screen.getByRole("link", { name: "Benchmark Tasks" })).toHaveAttribute(
      "href",
      "/tasks"
    );
    expect(screen.getByRole("link", { name: "Dataset Studio" })).toHaveAttribute(
      "href",
      "/datasets"
    );

    await waitFor(() => {
      expect(screen.getByText("API Connected")).toBeInTheDocument();
    });

    expect(
      screen.getByText("No benchmark runs recorded yet")
    ).toBeInTheDocument();
  });

  it("supports sidebar collapse/expand and theme switching", async () => {
    render(
      <AppShell>
        <DashboardPage />
      </AppShell>
    );

    await waitFor(() => {
      expect(screen.getByText("API Connected")).toBeInTheDocument();
    });

    const collapseButton = screen.getByRole("button", {
      name: "Collapse sidebar",
    });
    fireEvent.click(collapseButton);

    expect(
      screen.getByRole("button", { name: "Expand sidebar" })
    ).toBeInTheDocument();

    const themeButton = screen.getByRole("button", { name: /theme:/i });
    fireEvent.click(themeButton);
    expect(setThemeMock).toHaveBeenCalledWith("light");
  });
});
