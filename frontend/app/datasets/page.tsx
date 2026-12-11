import type { Metadata } from "next";
import { Database } from "lucide-react";

import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";

export const metadata: Metadata = {
  title: "Dataset Studio",
};

export default function DatasetsPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Dataset Studio"
        description="Curate, filter, and export verified execution trajectories as reproducible SFT and RL training datasets."
        statusLabel="Planned"
      />

      <EmptyState
        icon={Database}
        title="Synthetic dataset studio is not yet implemented"
        description="Trajectory filtering and dataset export (JSONL / Parquet) will be implemented after execution trajectories and evaluation scoring are operational."
        phaseLabel="Planned Phase"
        capabilities={[
          "Filter verified runs by environment version and score",
          "Export trajectories in SFT or RL transition formats",
          "Track record counts, storage URIs, and SHA-256 checksums",
          "Preserve exact filter_criteria for dataset reproducibility",
        ]}
        action={{ label: "Back to Dashboard", href: "/" }}
      />
    </div>
  );
}
