"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { modules } from "./navigation";

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  return <div className="min-h-screen md:grid md:grid-cols-[252px_minmax(0,1fr)]">
    <aside className="border-b border-border/80 bg-[#0a0e19]/90 px-5 py-5 md:sticky md:top-0 md:flex md:h-screen md:flex-col md:border-b-0 md:border-r md:px-4 md:py-6">
      <Link href="/dashboard" className="mb-7 flex items-center gap-3 px-2">
        <span className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-violet-500 to-blue-500 text-sm font-bold shadow-glow">N</span>
        <span><span className="block text-sm font-semibold tracking-[.22em]">NEXOVA</span><span className="mt-0.5 block text-[10px] tracking-[.18em] text-muted">INTELLIGENCE THAT EVOLVES</span></span>
      </Link>
      <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-[.18em] text-slate-500">Workspace</p>
      <nav aria-label="Main navigation" className="flex gap-1 overflow-x-auto md:flex-col md:overflow-visible">
        {modules.map((item) => {
          const active = pathname === item.href || (item.href !== "/dashboard" && pathname.startsWith(`${item.href}/`));
          return <Link key={item.href} href={item.href} aria-current={active ? "page" : undefined} className={`flex shrink-0 items-center gap-3 rounded-lg px-3 py-2.5 text-[12px] transition-colors ${active ? "bg-violet-400/10 text-violet-200 ring-1 ring-inset ring-violet-300/15" : "text-slate-400 hover:bg-white/[.04] hover:text-slate-100"}`}>
            <span aria-hidden="true" className={`w-4 text-center text-sm ${active ? "text-violet-300" : "text-slate-500"}`}>{item.icon}</span><span>{item.label}</span>
          </Link>;
        })}
      </nav>
      <div className="mt-auto hidden rounded-xl border border-border/70 bg-white/[.025] p-3 md:block">
        <p className="text-xs font-medium text-slate-300">Workspace status</p><p className="mt-1 text-[11px] text-muted">Connect services when you’re ready.</p>
      </div>
      <div className="mt-5 flex items-center gap-3 border-t border-border/70 px-2 pt-4">
        <span className="grid h-8 w-8 place-items-center rounded-full bg-gradient-to-br from-indigo-500/70 to-slate-700 text-xs font-semibold">NX</span>
        <span><span className="block text-xs font-medium text-slate-200">Your workspace</span><span className="block text-[10px] text-muted">Local environment</span></span>
      </div>
    </aside>
    <main className="min-w-0 px-5 py-7 md:px-10 md:py-9"><div className="mx-auto w-full max-w-[1440px]">{children}</div></main>
  </div>;
}
