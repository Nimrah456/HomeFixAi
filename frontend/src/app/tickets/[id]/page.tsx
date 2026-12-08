"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ArrowLeft, Download, Send } from "lucide-react";
import { api } from "@/lib/api";
import CausalGraphViewer from "@/components/CausalGraphViewer";
import DiagnosisPanel from "@/components/DiagnosisPanel";
import type { GraphPayload, TicketDetailResponse } from "@/lib/types";

export default function TicketDetailPage() {
  const params = useParams<{ id: string }>();
  const ticketId = params.id;

  const [detail, setDetail] = useState<TicketDetailResponse | null>(null);
  const [graph, setGraph] = useState<GraphPayload | null>(null);
  const [followUpText, setFollowUpText] = useState("");
  const [sending, setSending] = useState(false);

  const load = useCallback(() => {
    if (!ticketId) return;
    api.getTicket(ticketId).then(setDetail);
    api.ticketGraph(ticketId).then(setGraph).catch(() => null);
  }, [ticketId]);

  useEffect(() => {
    load();
  }, [load]);

  const handleFollowUp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!followUpText.trim() || !ticketId) return;
    setSending(true);
    try {
      const updated = await api.diagnoseTurn(ticketId, { message: followUpText });
      setDetail(updated);
      setFollowUpText("");
      api.ticketGraph(ticketId).then(setGraph).catch(() => null);
    } finally {
      setSending(false);
    }
  };

  const handleExportJson = () => {
    if (!detail) return;
    const blob = new Blob([JSON.stringify(detail, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `fieldpulse-ticket-${detail.ticket.id.slice(0, 8)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!detail) {
    return <div className="p-8 text-xs text-slate-400">Loading dispatch ticket dossier...</div>;
  }

  return (
    <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <Link href="/tickets" className="text-xs text-slate-400 hover:text-white inline-flex items-center gap-1">
            <ArrowLeft className="w-3.5 h-3.5" /> Back to Dispatch Tickets
          </Link>
          <h1 className="text-xl font-bold text-white">{detail.ticket.title}</h1>
          <div className="text-xs text-slate-400 font-mono">
            {detail.ticket.brand} · {detail.ticket.appliance_category} · Model {detail.ticket.model_number} · Status:{" "}
            <span className="text-amber-400 uppercase">{detail.ticket.status}</span>
          </div>
        </div>

        <button
          onClick={handleExportJson}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-[#11151d] border border-[#242e42] text-xs text-slate-200 hover:border-amber-500/40"
        >
          <Download className="w-3.5 h-3.5" /> Export Work Order JSON
        </button>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
        <div className="xl:col-span-7 space-y-4">
          <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4 space-y-4">
            {detail.messages.map((m) => (
              <div key={m.id} className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}>
                <div
                  className={`max-w-[90%] rounded-xl px-4 py-3 text-xs ${
                    m.role === "user"
                      ? "bg-amber-500 text-slate-950 font-medium"
                      : "bg-[#0b0e14] border border-[#222b3d] text-slate-200"
                  }`}
                >
                  {m.role === "user" ? (
                    <p>{m.content}</p>
                  ) : (
                    <div className="prose prose-invert prose-xs max-w-none">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>

          <form onSubmit={handleFollowUp} className="flex gap-2">
            <input
              type="text"
              value={followUpText}
              onChange={(e) => setFollowUpText(e.target.value)}
              placeholder="Add technician field observation or answer follow-up question..."
              className="flex-1 bg-[#11151d] border border-[#222b3d] rounded-lg px-3.5 py-2.5 text-xs text-white"
            />
            <button
              type="submit"
              disabled={sending || !followUpText.trim()}
              className="px-4 py-2.5 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-semibold text-xs inline-flex items-center gap-1.5"
            >
              <Send className="w-3.5 h-3.5" /> Update Triage
            </button>
          </form>

          <CausalGraphViewer graph={graph} />
        </div>

        <div className="xl:col-span-5">
          <DiagnosisPanel diagnosis={detail.latest_diagnosis} />
        </div>
      </div>
    </div>
  );
}
