"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  BookOpen,
  ClipboardList,
  Cpu,
  LayoutDashboard,
  Menu,
  Settings,
  Wrench,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import type { HealthStatus } from "@/lib/types";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: Cpu },
  { href: "/dashboard", label: "Fleet Dashboard", icon: LayoutDashboard },
  { href: "/triage", label: "Triage Workbench", icon: Wrench },
  { href: "/tickets", label: "Dispatch Tickets", icon: ClipboardList },
  { href: "/knowledge-base", label: "Knowledge Base", icon: BookOpen },
  { href: "/benchmarks", label: "Evaluation Lab", icon: BarChart3 },
  { href: "/settings", label: "Auth & Settings", icon: Settings },
];

export default function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth(null));
  }, []);

  return (
    <div className="min-h-screen flex bg-[#090b0f] text-slate-100">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-64 border-r border-[#1b2230] bg-[#0c0f15] shrink-0">
        <div className="px-5 py-5 border-b border-[#1b2230]">
          <Link href="/" className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-amber-500 text-slate-950 shadow-lg shadow-amber-500/20">
              <Activity className="w-5 h-5" />
            </div>
            <div>
              <div className="font-bold tracking-tight text-white text-base">
                FieldPulse <span className="text-amber-400">AI</span>
              </div>
              <div className="text-[11px] text-slate-400 font-mono">
                DISPATCH &amp; CAUSAL RAG
              </div>
            </div>
          </Link>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? "bg-amber-500/15 text-amber-400 border border-amber-500/30"
                    : "text-slate-400 hover:text-slate-100 hover:bg-[#141923]"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="p-4 border-t border-[#1b2230] text-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-slate-400">Engine Status</span>
            <span
              className={`inline-flex items-center gap-1.5 font-mono text-[11px] ${
                health?.status === "healthy" ? "text-emerald-400" : "text-amber-400"
              }`}
            >
              <span
                className={`w-2 h-2 rounded-full ${
                  health?.status === "healthy" ? "bg-emerald-400 animate-pulse" : "bg-amber-400"
                }`}
              />
              {health ? "ONLINE" : "CONNECTING"}
            </span>
          </div>
          {health && (
            <div className="text-[11px] text-slate-500 space-y-0.5 font-mono">
              <div>Clauses: {health.chunks_indexed}</div>
              <div>Graph: {health.graph_nodes}N / {health.graph_edges}E</div>
              <div className="truncate" title={health.llm_provider}>
                Mode: {health.llm_provider}
              </div>
            </div>
          )}
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/70" onClick={() => setMobileOpen(false)} />
          <div className="relative w-64 bg-[#0c0f15] border-r border-[#1b2230] p-4 flex flex-col z-10">
            <div className="flex items-center justify-between pb-4 border-b border-[#1b2230]">
              <span className="font-bold text-white">FieldPulse AI</span>
              <button onClick={() => setMobileOpen(false)} className="text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <nav className="mt-4 space-y-1">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active =
                  item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm ${
                      active ? "bg-amber-500/15 text-amber-400" : "text-slate-300"
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </nav>
          </div>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="lg:hidden flex items-center justify-between px-4 py-3 border-b border-[#1b2230] bg-[#0c0f15]">
          <button
            onClick={() => setMobileOpen(true)}
            className="p-2 rounded-lg border border-[#1b2230] text-slate-300"
            aria-label="Open Navigation"
          >
            <Menu className="w-5 h-5" />
          </button>
          <span className="font-bold text-sm tracking-wide">
            FieldPulse <span className="text-amber-400">AI</span>
          </span>
          <span className="text-[10px] font-mono px-2 py-1 rounded bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
            {health ? "LIVE" : "INIT"}
          </span>
        </header>

        <main className="flex-1 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
}
