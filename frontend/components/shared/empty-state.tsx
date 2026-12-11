import Link from "next/link";
import type { LucideIcon } from "lucide-react";
import { ArrowRight } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

export interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
  phaseLabel?: string;
  capabilities?: string[];
  action?: {
    label: string;
    href: string;
  };
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  phaseLabel = "Planned Module",
  capabilities,
  action,
}: EmptyStateProps) {
  return (
    <Card className="border-dashed">
      <CardContent className="flex flex-col items-start gap-5 p-6 sm:p-8">
        <div className="flex w-full flex-wrap items-center justify-between gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-md border border-border bg-muted text-foreground">
            <Icon className="h-5 w-5" aria-hidden="true" />
          </div>
          <Badge variant="outline">{phaseLabel}</Badge>
        </div>

        <div className="max-w-2xl space-y-2">
          <h2 className="text-base font-semibold tracking-tight">{title}</h2>
          <p className="text-sm leading-relaxed text-muted-foreground">
            {description}
          </p>
        </div>

        {capabilities && capabilities.length > 0 ? (
          <div className="w-full rounded-md border border-border bg-muted/40 p-4">
            <p className="mb-2 text-xs font-medium uppercase tracking-wider text-muted-foreground">
              Intended Scope
            </p>
            <ul className="grid gap-1.5 text-sm text-foreground/90 sm:grid-cols-2">
              {capabilities.map((item) => (
                <li key={item} className="flex items-start gap-2">
                  <span
                    className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-muted-foreground"
                    aria-hidden="true"
                  />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        ) : null}

        {action ? (
          <Button asChild variant="outline" size="sm">
            <Link href={action.href}>
              <span>{action.label}</span>
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </Button>
        ) : null}
      </CardContent>
    </Card>
  );
}
