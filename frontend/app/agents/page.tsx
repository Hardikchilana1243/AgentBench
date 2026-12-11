import type { Metadata } from "next";
import { Bot } from "lucide-react";

import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";

export const metadata: Metadata = {
  title: "Agents",
};

export default function AgentsPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Agent Management"
        description="Register and configure LLM-based, rule-based, and reinforcement learning agents for side-by-side benchmarking."
        statusLabel="Planned"
      />

      <EmptyState
        icon={Bot}
        title="Agent registry is not yet implemented"
        description="Agent configurations, model metadata, and adapter bindings will connect here once the backend agents table and execution interfaces are built."
        phaseLabel="Planned Phase"
        capabilities={[
          "Register LLM, rule-based, and RL policy agents",
          "Track model_name and inference hyperparameters",
          "Compare baseline rule agents against LLM agents",
          "Deactivate outdated agent configs without losing run history",
        ]}
        action={{ label: "Back to Dashboard", href: "/" }}
      />
    </div>
  );
}
