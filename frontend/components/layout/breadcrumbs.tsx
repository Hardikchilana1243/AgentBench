"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ChevronRight } from "lucide-react";

import { findNavItemByPath } from "@/lib/navigation";

export function Breadcrumbs() {
  const pathname = usePathname();
  const activeItem = findNavItemByPath(pathname);

  return (
    <nav aria-label="Breadcrumb" className="flex items-center text-sm">
      <ol className="flex items-center gap-1.5 text-muted-foreground">
        <li>
          <Link
            href="/"
            className="font-medium text-foreground/80 transition-colors hover:text-foreground"
          >
            AgentBench AI
          </Link>
        </li>
        {activeItem && activeItem.href !== "/" ? (
          <>
            <li aria-hidden="true">
              <ChevronRight className="h-3.5 w-3.5 text-muted-foreground/70" />
            </li>
            <li aria-current="page" className="font-medium text-foreground">
              {activeItem.title}
            </li>
          </>
        ) : (
          <>
            <li aria-hidden="true">
              <ChevronRight className="h-3.5 w-3.5 text-muted-foreground/70" />
            </li>
            <li aria-current="page" className="font-medium text-foreground">
              Dashboard
            </li>
          </>
        )}
      </ol>
    </nav>
  );
}
