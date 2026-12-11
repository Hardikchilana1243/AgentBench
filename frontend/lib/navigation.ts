import type { LucideIcon } from "lucide-react";
import {
  BarChart3,
  Bot,
  Boxes,
  Database,
  History,
  LayoutDashboard,
  ListChecks,
  Play,
} from "lucide-react";

export interface NavItem {
  title: string;
  href: string;
  icon: LucideIcon;
  description: string;
}

export interface NavGroup {
  label: string;
  items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    label: "Overview",
    items: [
      {
        title: "Dashboard",
        href: "/",
        icon: LayoutDashboard,
        description: "Platform connectivity, system status, and module roadmap.",
      },
    ],
  },
  {
    label: "Evaluation",
    items: [
      {
        title: "Environments",
        href: "/environments",
        icon: Boxes,
        description: "Simulated enterprise sandboxes and immutable version snapshots.",
      },
      {
        title: "Benchmark Tasks",
        href: "/tasks",
        icon: ListChecks,
        description: "Deterministic task specifications, initial states, and assertions.",
      },
      {
        title: "Run Benchmark",
        href: "/benchmarks",
        icon: Play,
        description: "Configure and launch reproducible agent evaluation episodes.",
      },
      {
        title: "Execution History",
        href: "/runs",
        icon: History,
        description: "Inspect step-by-step trajectories, tool calls, and state diffs.",
      },
    ],
  },
  {
    label: "Development",
    items: [
      {
        title: "Agents",
        href: "/agents",
        icon: Bot,
        description: "Register LLM-based, rule-based, and RL policy agents.",
      },
      {
        title: "Dataset Studio",
        href: "/datasets",
        icon: Database,
        description: "Curate and export verified execution trajectories for training.",
      },
    ],
  },
  {
    label: "Insights",
    items: [
      {
        title: "Analytics",
        href: "/analytics",
        icon: BarChart3,
        description: "Cross-agent reward comparisons, pass rates, and failure modes.",
      },
    ],
  },
];

export const ALL_NAV_ITEMS: NavItem[] = NAV_GROUPS.flatMap((group) => group.items);

export function findNavItemByPath(pathname: string): NavItem | undefined {
  if (pathname === "/") {
    return ALL_NAV_ITEMS.find((item) => item.href === "/");
  }
  return ALL_NAV_ITEMS.find(
    (item) => item.href !== "/" && pathname.startsWith(item.href)
  );
}
