import * as React from "react";

import { Badge } from "@/components/ui/badge";

export function PageHeader({
  title,
  description,
  statusLabel,
  actions,
}: {
  title: string;
  description: string;
  statusLabel?: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col gap-3 border-b border-border pb-5 sm:flex-row sm:items-start sm:justify-between">
      <div className="space-y-1">
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="text-xl font-semibold tracking-tight text-foreground sm:text-2xl">
            {title}
          </h1>
          {statusLabel ? <Badge variant="outline">{statusLabel}</Badge> : null}
        </div>
        <p className="max-w-3xl text-sm text-muted-foreground">{description}</p>
      </div>
      {actions ? <div className="flex shrink-0 items-center gap-2">{actions}</div> : null}
    </div>
  );
}
