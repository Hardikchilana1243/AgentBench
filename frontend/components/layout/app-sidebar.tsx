"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { PanelLeftClose, PanelLeftOpen } from "lucide-react";

import { BrandMark } from "@/components/shared/brand-mark";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { NAV_GROUPS } from "@/lib/navigation";
import { cn } from "@/lib/utils";

export function SidebarNavContent({
  collapsed = false,
  onNavigate,
}: {
  collapsed?: boolean;
  onNavigate?: () => void;
}) {
  const pathname = usePathname();

  return (
    <nav aria-label="Primary navigation" className="flex-1 space-y-5 overflow-y-auto px-2.5 py-4">
      {NAV_GROUPS.map((group) => (
        <div key={group.label} className="space-y-1">
          {!collapsed ? (
            <p className="px-2.5 pb-1 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
              {group.label}
            </p>
          ) : (
            <Separator className="mx-auto my-2 w-6" />
          )}

          <ul className="space-y-0.5">
            {group.items.map((item) => {
              const Icon = item.icon;
              const isActive =
                item.href === "/"
                  ? pathname === "/"
                  : pathname.startsWith(item.href);

              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    onClick={onNavigate}
                    aria-current={isActive ? "page" : undefined}
                    title={collapsed ? item.title : undefined}
                    className={cn(
                      "flex items-center gap-2.5 rounded-md px-2.5 py-2 text-sm font-medium transition-colors",
                      collapsed && "justify-center px-2",
                      isActive
                        ? "bg-accent text-accent-foreground shadow-2xs"
                        : "text-muted-foreground hover:bg-accent/60 hover:text-foreground"
                    )}
                  >
                    <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                    {!collapsed ? <span className="truncate">{item.title}</span> : null}
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );
}

export function AppSidebar({
  collapsed,
  onToggleCollapse,
}: {
  collapsed: boolean;
  onToggleCollapse: () => void;
}) {
  return (
    <aside
      aria-label="Sidebar"
      className={cn(
        "hidden shrink-0 flex-col border-r border-sidebar-border bg-sidebar text-sidebar-foreground transition-[width] duration-200 lg:flex",
        collapsed ? "w-16" : "w-64"
      )}
    >
      <div
        className={cn(
          "flex h-14 items-center border-b border-sidebar-border px-3",
          collapsed ? "justify-center" : "justify-between"
        )}
      >
        <Link
          href="/"
          className="flex items-center gap-2.5 rounded-md px-1 py-1 text-sm font-semibold tracking-tight text-foreground"
        >
          <BrandMark className="h-5 w-5 text-foreground" />
          {!collapsed ? <span>AgentBench AI</span> : null}
        </Link>

        {!collapsed ? (
          <Button
            type="button"
            variant="ghost"
            size="icon"
            onClick={onToggleCollapse}
            aria-label="Collapse sidebar"
            className="h-7 w-7 text-muted-foreground"
          >
            <PanelLeftClose className="h-4 w-4" aria-hidden="true" />
          </Button>
        ) : null}
      </div>

      <SidebarNavContent collapsed={collapsed} />

      <div className="border-t border-sidebar-border p-2.5">
        {collapsed ? (
          <Button
            type="button"
            variant="ghost"
            size="icon"
            onClick={onToggleCollapse}
            aria-label="Expand sidebar"
            className="mx-auto flex h-8 w-8 text-muted-foreground"
          >
            <PanelLeftOpen className="h-4 w-4" aria-hidden="true" />
          </Button>
        ) : (
          <div className="px-2 py-1 text-[11px] text-muted-foreground">
            <p className="font-medium text-foreground/80">Foundation Phase</p>
            <p className="font-mono">v0.1.0</p>
          </div>
        )}
      </div>
    </aside>
  );
}
