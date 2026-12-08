"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Search, Trash2, ArrowRight, Plus } from "lucide-react";
import { api } from "@/lib/api";
import type { DispatchTicket } from "@/lib/types";

const CATEGORIES = ["All", "Washing Machine", "Refrigerator", "Air Conditioner", "Dishwasher", "Microwave", "Oven"];
const STATUSES = ["All", "open", "in_progress", "dispatched", "resolved", "closed"];

export default function TicketsPage() {
  const [tickets, setTickets] = useState<DispatchTicket[]>([]);
  const [category, setCategory] = useState("All");
  const [status, setStatus] = useState("All");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    setLoading(true);
    api
      .listTickets({ category, status, q: search || undefined })
      .then(setTickets)
      .finally(() => setLoading(false));
  }, [category, status, search]);

  useEffect(() => {
    load();
  }, [load]);

  const handleStatusChange = async (id: string, nextStatus: string) => {
    await api.updateTicketStatus(id, nextStatus);
    load();
  };

  const handleDelete = async (id: string) => {
    await api.deleteTicket(id);
    load();
  };

  return (
    <div className="p-6 lg:p-8 max-w-6xl mx-auto space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">Dispatch Tickets &amp; Saved Sessions</h1>
          <p className="text-xs text-slate-400">
            Persistent triage history, dispatch routing status, and parts cost estimates.
          </p>
        </div>
        <Link
          href="/triage"
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-semibold text-xs"
        >
          <Plus className="w-4 h-4" /> Create Ticket
        </Link>
      </div>

      {/* Filters */}
      <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4 flex flex-wrap gap-3 items-center">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by title, brand, or fault..."
            className="w-full bg-[#0b0e14] border border-[#222b3d] rounded-lg pl-9 pr-3 py-2 text-xs text-white"
          />
        </div>

        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="bg-[#0b0e14] border border-[#222b3d] rounded-lg px-3 py-2 text-xs text-slate-200"
        >
          {CATEGORIES.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>

        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="bg-[#0b0e14] border border-[#222b3d] rounded-lg px-3 py-2 text-xs text-slate-200"
        >
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      {/* List */}
      <div className="space-y-3">
        {loading ? (
          <div className="text-xs text-slate-400 p-6 text-center">Loading dispatch tickets...</div>
        ) : tickets.length === 0 ? (
          <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-8 text-center text-xs text-slate-400">
            No matching tickets found.
          </div>
        ) : (
          tickets.map((t) => (
            <div
              key={t.id}
              className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4 flex flex-wrap items-center justify-between gap-4"
            >
              <div className="space-y-1 min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Link href={`/tickets/${t.id}`} className="font-semibold text-sm text-white hover:text-amber-400">
                    {t.title}
                  </Link>
                  <span className="font-mono text-[10px] px-2 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30">
                    {t.severity} · {t.dispatch_decision}
                  </span>
                </div>
                <div className="text-xs text-slate-400">
                  {t.brand} {t.appliance_category} · {t.primary_cause || "Awaiting clarification"} · Est. $
                  {t.estimated_cost_usd.toFixed(0)} ({t.estimated_minutes}m)
                </div>
              </div>

              <div className="flex items-center gap-2">
                <select
                  value={t.status}
                  onChange={(e) => handleStatusChange(t.id, e.target.value)}
                  className="bg-[#0b0e14] border border-[#222b3d] rounded-lg px-2.5 py-1.5 text-xs font-mono text-slate-200"
                >
                  {STATUSES.filter((s) => s !== "All").map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
                <Link
                  href={`/tickets/${t.id}`}
                  className="p-2 rounded-lg bg-[#0b0e14] border border-[#222b3d] text-slate-300 hover:text-amber-400"
                  title="Open Ticket Dossier"
                >
                  <ArrowRight className="w-4 h-4" />
                </Link>
                <button
                  onClick={() => handleDelete(t.id)}
                  className="p-2 rounded-lg bg-[#0b0e14] border border-[#222b3d] text-slate-400 hover:text-red-400"
                  title="Delete Ticket"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
