import Link from "next/link";
import { ArrowRight, History } from "lucide-react";

import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { DashboardHealthOverview } from "@/features/system-health/dashboard-health-overview";
import { ALL_NAV_ITEMS } from "@/lib/navigation";

const MODULE_STATUS_BY_HREF: Record<string, string> = {
  "/environments": "DB Schema Ready",
  "/tasks": "Planned",
  "/benchmarks": "Planned",
  "/runs": "Planned",
  "/agents": "Planned",
  "/datasets": "Planned",
  "/analytics": "Planned",
};

export default function DashboardPage() {
  const featureModules = ALL_NAV_ITEMS.filter((item) => item.href !== "/");

  return (
    <div className="space-y-8">
      <PageHeader
        title="AgentBench AI Control Plane"
        description="Operational workspace for evaluating AI agents inside deterministic simulated enterprise environments, inspecting state-level assertions, and curating trajectory datasets."
        statusLabel="Foundation Phase"
      />

      <DashboardHealthOverview />

      <section aria-labelledby="platform-modules-heading" className="space-y-3">
        <div>
          <h2
            id="platform-modules-heading"
            className="text-sm font-semibold tracking-tight text-foreground"
          >
            Platform Modules
          </h2>
          <p className="text-xs text-muted-foreground">
            Route architecture established for upcoming evaluation, execution, and
            dataset workflows.
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {featureModules.map((module) => {
            const Icon = module.icon;
            const status = MODULE_STATUS_BY_HREF[module.href] ?? "Planned";
            return (
              <Link
                key={module.href}
                href={module.href}
                className="group block rounded-lg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
              >
                <Card className="h-full transition-colors group-hover:border-foreground/30">
                  <CardHeader className="flex flex-row items-start justify-between space-y-0 pb-3">
                    <div className="flex h-8 w-8 items-center justify-center rounded-md border border-border bg-muted text-foreground">
                      <Icon className="h-4 w-4" aria-hidden="true" />
                    </div>
                    <Badge variant="outline">{status}</Badge>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <CardTitle className="text-sm">{module.title}</CardTitle>
                      <ArrowRight
                        className="h-3.5 w-3.5 text-muted-foreground transition-transform group-hover:translate-x-0.5"
                        aria-hidden="true"
                      />
                    </div>
                    <CardDescription>{module.description}</CardDescription>
                  </CardContent>
                </Card>
              </Link>
            );
          })}
        </div>
      </section>

      <section aria-labelledby="recent-activity-heading" className="space-y-3">
        <div>
          <h2
            id="recent-activity-heading"
            className="text-sm font-semibold tracking-tight text-foreground"
          >
            Recent Benchmark Activity
          </h2>
          <p className="text-xs text-muted-foreground">
            Execution telemetry will appear here once the benchmark runner and
            persistence APIs are implemented.
          </p>
        </div>

        <EmptyState
          icon={History}
          title="No benchmark runs recorded yet"
          description="Only PostgreSQL connectivity, environment foundation tables, and the platform shell are active in this phase. Real execution trajectories, rewards, and evaluation assertions will surface once the environment engine and runner are connected."
          phaseLabel="Awaiting Backend Engine"
          action={{ label: "Explore Environments", href: "/environments" }}
        />
      </section>
    </div>
  );
}
