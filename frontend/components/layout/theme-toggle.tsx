"use client";

import { useSyncExternalStore } from "react";
import { Monitor, Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";

import { Button } from "@/components/ui/button";

const emptySubscribe = () => () => {};

function useIsMounted(): boolean {
  return useSyncExternalStore(
    emptySubscribe,
    () => true,
    () => false
  );
}

const THEME_ORDER = ["system", "light", "dark"] as const;

export function ThemeToggle() {
  const mounted = useIsMounted();
  const { theme, resolvedTheme, setTheme } = useTheme();

  if (!mounted) {
    return (
      <Button
        type="button"
        variant="ghost"
        size="icon"
        aria-label="Toggle color theme"
        disabled
      >
        <Monitor className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
      </Button>
    );
  }

  const currentTheme = theme ?? "system";
  const currentIndex = THEME_ORDER.indexOf(
    currentTheme as (typeof THEME_ORDER)[number]
  );
  const nextTheme =
    THEME_ORDER[(currentIndex + 1) % THEME_ORDER.length] ?? "light";

  const Icon =
    currentTheme === "light"
      ? Sun
      : currentTheme === "dark"
        ? Moon
        : Monitor;

  const label = `Theme: ${currentTheme}${
    currentTheme === "system" && resolvedTheme ? ` (${resolvedTheme})` : ""
  }. Switch to ${nextTheme}.`;

  return (
    <Button
      type="button"
      variant="ghost"
      size="sm"
      onClick={() => setTheme(nextTheme)}
      aria-label={label}
      title={label}
      className="h-8 gap-1.5 px-2 text-xs text-muted-foreground hover:text-foreground"
    >
      <Icon className="h-4 w-4" aria-hidden="true" />
      <span className="hidden capitalize sm:inline">{currentTheme}</span>
    </Button>
  );
}
