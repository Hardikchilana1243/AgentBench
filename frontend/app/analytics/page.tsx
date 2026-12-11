import type { Metadata } from "next";
import { BarChart3 } from "lucide-react";

import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";

export const metadata: Metadata = {
  title: "Analytics",
};

export default function AnalyticsPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Analytics"
        description="Compare pass rates, reward distributions, and failure modes across agents, tasks, and environment versions."
        statusLabel="Planned"
      />

      <EmptyState
        icon={BarChart3}
        title="Benchmark analytics are awaiting real evaluation data"
        description="Charts and comparative metrics are intentionally omitted until real evaluation_results and evaluation_checks are persisted by the backend."
        phaseLabel="Planned Phase"
        capabilities={[
          "Compare agent pass rates across task difficulty tiers",
          "Visualize reward trajectories and step efficiency",
          "Break down failing assertions by check_name",
          "Filter cohorts strictly by EnvironmentVersion",
        ]}
        action={{ label: "Back to Dashboard", href: "/" }}
      />
    </div>
  );
}
