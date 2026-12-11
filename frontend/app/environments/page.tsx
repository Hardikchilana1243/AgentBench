import type { Metadata } from "next";
import { Boxes } from "lucide-react";

import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";

export const metadata: Metadata = {
  title: "Environments",
};

export default function EnvironmentsPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Environment Explorer"
        description="Browse simulated enterprise sandboxes, inspect immutable version snapshots, and review deterministic state schemas."
        statusLabel="DB Schema Ready"
      />

      <EmptyState
        icon={Boxes}
        title="Environment registry UI is awaiting API endpoints"
        description="The PostgreSQL tables (environments and environment_versions) and Alembic migrations are implemented in the backend. REST endpoints for listing environments and inspecting versioned JSONB configurations will connect to this view in the next phase."
        phaseLabel="API Pending"
        capabilities={[
          "List active and archived enterprise environments by slug",
          "Inspect immutable EnvironmentVersion JSONB snapshots",
          "Compare configuration diffs across version numbers",
          "Verify schema_version compatibility before task binding",
        ]}
        action={{ label: "Back to Dashboard", href: "/" }}
      />
    </div>
  );
}
