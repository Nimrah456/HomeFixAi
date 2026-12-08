"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AlertCircle, ArrowUpRight, CheckCircle2, Clock, Plus, Truck, Wrench } from "lucide-react";
import { api } from "@/lib/api";
import type { DispatchTicket, FleetAnalytics } from "@/lib/types";

export default function FleetDashboardPage() {
  const [analytics, setAnalytics] = useState<FleetAnalytics | null>(null);
  const [tickets, setTickets] = useState<DispatchTicket[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.fleetAnalytics(), api.listTickets()])
      .then(([a, t]) => {
        setAnalytics(a);
        setTickets(t);
      })
      .catch((err) => setError(err.message));
  }, []);

  if (error) {
    return (
      <div className="p-8 max-w-4xl mx-auto">
        <div className="rounded-xl border border-red-500/40 bg-red-950/30 p-5 text-sm text-red-200 flex items-center gap-3">
          <AlertCircle className="w-5 h-5 text-red-400" />
          <span>Unable to reach FieldPulse backend API: {error}</span>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 lg:p-8 max-w-6xl mx-auto space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Fleet Operations Dashboard</h1>
          <p className="text-xs text-slate-400">
            Live triage throughput, dispatch routing distribution, and knowledge-graph coverage.
          </p>
        </div>
        <Link
          href="/triage"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-semibold text-xs transition"
        >
          <Plus className="w-4 h-4" /> New Triage Ticket
        </Link>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4 space-y-1">
          <div className="text-[11px] font-mono text-slate-400 flex items-center gap-1.5">
            <Wrench className="w-3.5 h-3.5 text-amber-400" /> TOTAL TICKETS
          </div>
          <div className="text-2xl font-bold font-mono text-white">{analytics?.total_tickets ?? "—"}</div>
          <div className="text-[11px] text-slate-500">
            {analytics ? `${analytics.open_tickets} active · ${analytics.resolved_tickets} resolved` : ""}
          </div>
        </div>

        <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4 space-y-1">
          <div className="text-[11px] font-mono text-slate-400 flex items-center gap-1.5">
            <Truck className="w-3.5 h-3.5 text-sky-400" /> TECH DISPATCHES
          </div>
          <div className="text-2xl font-bold font-mono text-sky-400">
            {analytics ? analytics.tech_dispatch_count + analytics.emergency_shutoff_count : "—"}
          </div>
          <div className="text-[11px] text-slate-500">
            {analytics ? `${analytics.emergency_shutoff_count} emergency shutoffs` : ""}
          </div>
        </div>

        <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4 space-y-1">
          <div className="text-[11px] font-mono text-slate-400 flex items-center gap-1.5">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" /> AVG EST. PARTS COST
          </div>
          <div className="text-2xl font-bold font-mono text-emerald-400">
            {analytics ? `$${analytics.avg_estimated_cost_usd.toFixed(0)}` : "—"}
          </div>
          <div className="text-[11px] text-slate-500">First-time-fix SKU baseline</div>
        </div>

        <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4 space-y-1">
          <div className="text-[11px] font-mono text-slate-400 flex items-center gap-1.5">
            <Clock className="w-3.5 h-3.5 text-purple-400" /> AVG TRIAGE LATENCY
          </div>
          <div className="text-2xl font-bold font-mono text-white">
            {analytics ? `${analytics.avg_latency_ms.toFixed(1)} ms` : "—"}
          </div>
          <div className="text-[11px] text-slate-500">6-stage pipeline execution</div>
        </div>
      </div>

      {/* Category & Decision Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-5 space-y-3">
          <h2 className="text-sm font-bold text-white">Tickets by Appliance Category</h2>
          <div className="space-y-2.5">
            {(analytics?.category_breakdown || []).map((row) => {
              const pct = analytics?.total_tickets
                ? Math.round((row.count / analytics.total_tickets) * 100)
                : 0;
              return (
                <div key={row.category} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-300">{row.category}</span>
                    <span className="font-mono text-slate-400">{row.count} ({pct}%)</span>
                  </div>
                  <div className="h-2 rounded-full bg-[#0b0e14] overflow-hidden">
                    <div className="h-full bg-amber-500 rounded-full" style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-5 space-y-3">
          <h2 className="text-sm font-bold text-white">Top Diagnosed Root Causes</h2>
          <div className="space-y-2">
            {(analytics?.top_faults || []).map((row) => (
              <div
                key={row.fault}
                className="flex items-center justify-between text-xs rounded-lg bg-[#0b0e14] border border-[#1b2230] px-3 py-2"
              >
                <span className="text-slate-200 truncate pr-3">{row.fault}</span>
                <span className="font-mono text-amber-400 shrink-0">{row.count}</span>
              </div>
            ))}
            {(!analytics || analytics.top_faults.length === 0) && (
              <div className="text-xs text-slate-500">No diagnosed faults recorded yet.</div>
            )}
          </div>
        </div>
      </div>

      {/* Recent Dispatch Tickets */}
      <div className="rounded-xl border border-[#1b2230] bg-[#11151d] overflow-hidden">
        <div className="px-5 py-4 border-b border-[#1b2230] flex items-center justify-between">
          <h2 className="text-sm font-bold text-white">Recent Dispatch Queue</h2>
          <Link href="/tickets" className="text-xs text-amber-400 hover:underline flex items-center gap-1">
            View all <ArrowUpRight className="w-3.5 h-3.5" />
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#0b0e14] text-slate-400 font-mono text-[11px]">
              <tr>
                <th className="px-4 py-3">Ticket</th>
                <th className="px-4 py-3">Appliance</th>
                <th className="px-4 py-3">Routing</th>
                <th className="px-4 py-3">Primary Suspect</th>
                <th className="px-4 py-3">Est. Cost</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1b2230]">
              {tickets.slice(0, 8).map((t) => (
                <tr key={t.id} className="hover:bg-[#161c28]/50">
                  <td className="px-4 py-3 font-medium text-white">
                    <Link href={`/tickets/${t.id}`} className="hover:text-amber-400">
                      {t.title}
                    </Link>
                  </td>
                  <td className="px-4 py-3 text-slate-300">
                    {t.brand} {t.appliance_category}
                  </td>
                  <td className="px-4 py-3 font-mono text-[11px] text-amber-300">
                    {t.dispatch_decision}
                  </td>
                  <td className="px-4 py-3 text-slate-400 max-w-xs truncate">
                    {t.primary_cause || "Pending"}
                  </td>
                  <td className="px-4 py-3 font-mono text-emerald-400">${t.estimated_cost_usd.toFixed(0)}</td>
                  <td className="px-4 py-3">
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-200 font-mono text-[10px] uppercase">
                      {t.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
