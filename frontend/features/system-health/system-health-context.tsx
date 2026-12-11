"use client";

import * as React from "react";

import {
  useSystemHealth,
  type UseSystemHealthReturn,
} from "@/hooks/use-system-health";

const SystemHealthContext = React.createContext<UseSystemHealthReturn | null>(
  null
);

export function SystemHealthProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  const value = useSystemHealth();
  return (
    <SystemHealthContext.Provider value={value}>
      {children}
    </SystemHealthContext.Provider>
  );
}

export function useSharedSystemHealth(): UseSystemHealthReturn {
  const context = React.useContext(SystemHealthContext);
  if (!context) {
    throw new Error(
      "useSharedSystemHealth must be used within SystemHealthProvider"
    );
  }
  return context;
}
