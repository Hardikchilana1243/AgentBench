import type { Metadata } from "next";
import { ListChecks } from "lucide-react";

import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";

export const metadata: Metadata = {
  title: "Benchmark Tasks",
};

export default function TasksPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Benchmark Task Builder"
        description="Author versioned benchmark tasks pinned to specific environment snapshots with deterministic initial and expected states."
        statusLabel="Planned"
      />

      <EmptyState
        icon={ListChecks}
        title="Benchmark task management is not yet implemented"
        description="Task definitions and immutable task versions will be added after the core environment engine and task schema migrations are built."
        phaseLabel="Planned Phase"
        capabilities={[
          "Bind tasks to a pinned EnvironmentVersion snapshot",
          "Define initial_state_snapshot and expected_state_spec",
          "Configure max_steps, timeout_seconds, and reward weights",
          "Version task prompts without invalidating historical runs",
        ]}
        action={{ label: "Back to Dashboard", href: "/" }}
      />
    </div>
  );
}
