"use client";

import { useState } from "react";
import Link from "next/link";
import { Menu } from "lucide-react";

import { SidebarNavContent } from "@/components/layout/app-sidebar";
import { BrandMark } from "@/components/shared/brand-mark";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";

export function MobileNav() {
  const [open, setOpen] = useState(false);

  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger asChild>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          aria-label="Open navigation menu"
          className="lg:hidden"
        >
          <Menu className="h-5 w-5" aria-hidden="true" />
        </Button>
      </SheetTrigger>
      <SheetContent title="AgentBench AI Navigation" className="p-0">
        <div className="flex h-14 items-center border-b border-sidebar-border px-4">
          <Link
            href="/"
            onClick={() => setOpen(false)}
            className="flex items-center gap-2.5 text-sm font-semibold tracking-tight text-foreground"
          >
            <BrandMark className="h-5 w-5" />
            <span>AgentBench AI</span>
          </Link>
        </div>
        <SidebarNavContent onNavigate={() => setOpen(false)} />
      </SheetContent>
    </Sheet>
  );
}
