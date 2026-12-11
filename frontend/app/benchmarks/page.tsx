import type { Metadata } from "next";
import { Play } from "lucide-react";

import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";

export const metadata: Metadata = {
  title: "Run Benchmark",
};

export default function BenchmarksPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Run Benchmark"
        description="Launch reproducible agent evaluation runs with deterministic RNG seeds against versioned enterprise environments."
        statusLabel="Planned"
      />

      <EmptyState
        icon={Play}
        title="Benchmark execution runner is not yet implemented"
        description="Interactive run configuration and episode dispatching will be enabled once the backend execution engine, sandbox runtime, and agent adapters are built."
        phaseLabel="Planned Phase"
        capabilities={[
          "Select an EnvironmentVersion, TaskVersion, and Agent",
          "Specify deterministic seed and execution budget",
          "Track live episode lifecycle (pending, running, completed)",
          "Capture initial and final state snapshots automatically",
        ]}
        action={{ label: "Back to Dashboard", href: "/" }}
      />
    </div>
  );
}
