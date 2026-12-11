import type { Metadata } from "next";
import { History } from "lucide-react";

import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";

export const metadata: Metadata = {
  title: "Execution History",
};

export default function RunsPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Execution History"
        description="Audit recorded benchmark episodes, step-level tool calls, state diffs, rewards, and deterministic evaluation checks."
        statusLabel="Planned"
      />

      <EmptyState
        icon={History}
        title="Execution trajectory viewer is not yet implemented"
        description="No benchmark runs exist yet. Once execution_steps and evaluation_checks are implemented in the backend, this view will render full RL trajectories and assertion breakdowns."
        phaseLabel="Planned Phase"
        capabilities={[
          "Inspect step-by-step action inputs and observations",
          "Diff initial_state_snapshot against final_state_snapshot",
          "Review individual evaluation_checks and failure reasons",
          "Replay runs deterministically using stored seeds",
        ]}
        action={{ label: "Back to Dashboard", href: "/" }}
      />
    </div>
  );
}
