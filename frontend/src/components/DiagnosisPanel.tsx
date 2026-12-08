"use client";

import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Clock,
  Cpu,
  ShieldAlert,
  Wrench,
} from "lucide-react";
import type { StructuredDiagnosis } from "@/lib/types";

const DECISION_STYLES: Record<string, string> = {
  EMERGENCY_SHUTOFF: "bg-red-500/15 text-red-400 border-red-500/40",
  DISPATCH_CERTIFIED_TECH: "bg-amber-500/15 text-amber-400 border-amber-500/40",
  PARTS_AND_DIY_GUIDED: "bg-emerald-500/15 text-emerald-400 border-emerald-500/40",
  NEEDS_CLARIFICATION: "bg-sky-500/15 text-sky-400 border-sky-500/40",
};

export default function DiagnosisPanel({ diagnosis }: { diagnosis: StructuredDiagnosis | null }) {
  if (!diagnosis) {
    return (
      <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-6 text-sm text-slate-400">
        Submit a fault report to generate structured causal diagnostics, spare-parts estimates, and manual citations.
      </div>
    );
  }

  const badgeStyle =
    DECISION_STYLES[diagnosis.dispatch_decision] || DECISION_STYLES.NEEDS_CLARIFICATION;

  return (
    <div className="space-y-4">
      {/* Routing Decision & Telemetry Header */}
      <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className={`px-2.5 py-1 rounded-md border text-xs font-mono font-bold ${badgeStyle}`}>
            {diagnosis.dispatch_decision} · {diagnosis.severity}
          </span>
          <span className="text-[11px] font-mono text-slate-400 flex items-center gap-1">
            <Clock className="w-3.5 h-3.5" /> {diagnosis.latency_ms.toFixed(1)} ms · {diagnosis.retrieval_mode}
          </span>
        </div>

        <p className="text-xs text-slate-300 leading-relaxed">{diagnosis.dispatch_rationale}</p>

        <div className="grid grid-cols-3 gap-2 pt-1 text-center">
          <div className="rounded-lg bg-[#0b0e14] border border-[#1b2230] p-2">
            <div className="text-[10px] uppercase text-slate-500">Appliance</div>
            <div className="text-xs font-semibold text-white truncate">{diagnosis.appliance_category}</div>
          </div>
          <div className="rounded-lg bg-[#0b0e14] border border-[#1b2230] p-2">
            <div className="text-[10px] uppercase text-slate-500">Est. Parts</div>
            <div className="text-xs font-mono font-semibold text-emerald-400">
              ${diagnosis.estimated_total_cost_usd.toFixed(0)}
            </div>
          </div>
          <div className="rounded-lg bg-[#0b0e14] border border-[#1b2230] p-2">
            <div className="text-[10px] uppercase text-slate-500">Est. Labor</div>
            <div className="text-xs font-mono font-semibold text-amber-400">
              {diagnosis.estimated_repair_minutes} min
            </div>
          </div>
        </div>
      </div>

      {/* Safety Gatekeeper */}
      <div
        className={`rounded-xl border p-4 space-y-1.5 ${
          diagnosis.safety_mandate.hazard_level === "CRITICAL"
            ? "bg-red-950/40 border-red-500/40 text-red-200"
            : diagnosis.safety_mandate.hazard_level === "MODERATE"
            ? "bg-amber-950/30 border-amber-500/30 text-amber-200"
            : "bg-[#11151d] border-[#1b2230] text-slate-300"
        }`}
      >
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider">
          {diagnosis.safety_mandate.hazard_level === "CRITICAL" ? (
            <ShieldAlert className="w-4 h-4 text-red-400" />
          ) : (
            <AlertTriangle className="w-4 h-4 text-amber-400" />
          )}
          <span>Safety Mandate · {diagnosis.safety_mandate.hazard_level}</span>
        </div>
        <p className="text-xs leading-relaxed">{diagnosis.safety_mandate.mandate_text}</p>
      </div>

      {/* Ranked Root Causes */}
      <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4 space-y-3">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-300">
          <Cpu className="w-4 h-4 text-amber-400" />
          <span>Ranked Causal Hypotheses ({diagnosis.ranked_causes.length})</span>
        </div>

        {diagnosis.ranked_causes.length === 0 ? (
          <p className="text-xs text-slate-500">No fault hypothesis cleared evidence threshold yet.</p>
        ) : (
          <div className="space-y-3">
            {diagnosis.ranked_causes.map((cause, idx) => (
              <div
                key={cause.fault_id}
                className="rounded-lg border border-[#1e2636] bg-[#0b0e14] p-3 space-y-2"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="text-xs font-semibold text-white">
                      #{idx + 1} {cause.name}
                    </div>
                    <div className="text-[11px] text-slate-400">{cause.subsystem}</div>
                  </div>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30 shrink-0">
                    {cause.evidence_strength}
                  </span>
                </div>

                {cause.confirmed_signals.length > 0 && (
                  <div className="text-[11px] text-emerald-300/90 space-y-0.5">
                    {cause.confirmed_signals.map((sig, i) => (
                      <div key={i} className="flex items-start gap-1.5">
                        <CheckCircle2 className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                        <span>{sig}</span>
                      </div>
                    ))}
                  </div>
                )}

                {cause.safe_checks.length > 0 && (
                  <ul className="list-disc pl-4 text-[11px] text-slate-400 space-y-0.5">
                    {cause.safe_checks.slice(0, 2).map((step, i) => (
                      <li key={i}>{step}</li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Predicted Replacement Parts */}
      {diagnosis.recommended_parts.length > 0 && (
        <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4 space-y-2.5">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-300">
            <Wrench className="w-4 h-4 text-emerald-400" />
            <span>Predicted Replacement Parts (First-Time Fix)</span>
          </div>
          <div className="space-y-2">
            {diagnosis.recommended_parts.map((part) => (
              <div
                key={part.sku}
                className="flex items-center justify-between gap-2 rounded-lg bg-[#0b0e14] border border-[#1e2636] px-3 py-2 text-xs"
              >
                <div className="min-w-0">
                  <div className="font-mono text-emerald-400 font-semibold">{part.sku}</div>
                  <div className="text-slate-300 truncate">{part.name}</div>
                </div>
                <div className="text-right font-mono shrink-0">
                  <div className="text-white">${part.estimated_cost_usd.toFixed(0)}</div>
                  <div className="text-[10px] text-slate-500">{part.estimated_labor_minutes}m</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Grounded Evidence Citations */}
      <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4 space-y-2.5">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-300">
          <BookOpen className="w-4 h-4 text-sky-400" />
          <span>Manual Clause Citations ({diagnosis.evidence_citations.length})</span>
        </div>
        {diagnosis.evidence_citations.slice(0, 4).map((cite) => (
          <div
            key={cite.chunk_id}
            className="rounded-lg border border-[#1e2636] bg-[#0b0e14] p-3 space-y-1.5 text-xs"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="font-semibold text-sky-300 truncate">{cite.document_title}</span>
              <span className="font-mono text-[10px] text-slate-400 shrink-0">
                p.{cite.page_number} · score {cite.retrieval_score.toFixed(2)}
              </span>
            </div>
            <div className="text-[11px] text-slate-400 line-clamp-3">{cite.snippet}</div>
            <div className="flex flex-wrap gap-1 pt-0.5">
              {cite.retrieval_channels.map((ch) => (
                <span
                  key={ch}
                  className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-300"
                >
                  {ch}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>

      {/* Agentic Pipeline Execution Trace */}
      <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4 space-y-2">
        <div className="text-xs font-bold uppercase tracking-wider text-slate-400">
          Agentic Pipeline Trace
        </div>
        <div className="space-y-1.5">
          {diagnosis.triage_trace.map((step, idx) => (
            <div
              key={idx}
              className="flex items-start justify-between gap-2 text-[11px] border-b border-[#1b2230] pb-1.5 last:border-none"
            >
              <div>
                <div className="font-semibold text-slate-200">{step.stage}</div>
                <div className="text-slate-400">{step.summary}</div>
              </div>
              <span className="font-mono text-slate-500 shrink-0">{step.duration_ms.toFixed(1)}ms</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
