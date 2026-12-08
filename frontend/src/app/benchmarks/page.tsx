"use client";

import { useEffect, useState } from "react";
import { BarChart3, Loader2, Play } from "lucide-react";
import { api } from "@/lib/api";
import type { BenchmarkReport } from "@/lib/types";

export default function BenchmarksPage() {
  const [report, setReport] = useState<BenchmarkReport | null>(null);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    api.latestBenchmark().then(setReport).catch(() => null);
  }, []);

  const handleRun = async () => {
    setRunning(true);
    try {
      const res = await api.runBenchmark();
      setReport(res);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="p-6 lg:p-8 max-w-6xl mx-auto space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-amber-400" />
            <span>Quantitative Evaluation &amp; Ablation Lab</span>
          </h1>
          <p className="text-xs text-slate-400">
            Reproducible 30-case multi-appliance benchmark comparing Baseline Dense-Only RAG against BM25, Hybrid RRF, and FieldPulse Full Engine.
          </p>
        </div>

        <button
          onClick={handleRun}
          disabled={running}
          className="px-4 py-2.5 rounded-lg bg-amber-500 hover:bg-amber-400 disabled:opacity-50 text-slate-950 font-semibold text-xs inline-flex items-center gap-2"
        >
          {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
          <span>Run Live Ablation Benchmark</span>
        </button>
      </div>

      {report && (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4">
              <div className="text-[11px] font-mono text-slate-400">RECALL@5 LIFT</div>
              <div className="text-2xl font-bold font-mono text-emerald-400">
                +{(Number(report.summary_highlights.recall_at_5_lift_abs || 0) * 100).toFixed(1)}%
              </div>
              <div className="text-[11px] text-slate-500">vs Baseline Dense-Only</div>
            </div>
            <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4">
              <div className="text-[11px] font-mono text-slate-400">MRR LIFT</div>
              <div className="text-2xl font-bold font-mono text-sky-400">
                +{Number(report.summary_highlights.mrr_lift_abs || 0).toFixed(3)}
              </div>
              <div className="text-[11px] text-slate-500">Mean Reciprocal Rank gain</div>
            </div>
            <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4">
              <div className="text-[11px] font-mono text-slate-400">FAULT TOP-1 LIFT</div>
              <div className="text-2xl font-bold font-mono text-amber-400">
                +{(Number(report.summary_highlights.top1_fault_lift_abs || 0) * 100).toFixed(1)}%
              </div>
              <div className="text-[11px] text-slate-500">Causal graph fault inference</div>
            </div>
            <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4">
              <div className="text-[11px] font-mono text-slate-400">HAZARD RECALL (FULL)</div>
              <div className="text-2xl font-bold font-mono text-red-400">
                {(Number(report.summary_highlights.hazard_recall_full || 0) * 100).toFixed(1)}%
              </div>
              <div className="text-[11px] text-slate-500">Critical gas/HV/refrigerant detection</div>
            </div>
          </div>

          {/* Visual Bar Chart */}
          <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-5 space-y-4">
            <h2 className="text-sm font-bold text-white">Pipeline Comparison (Recall@5 · MRR · Fault Top-1)</h2>
            <div className="space-y-4">
              {report.pipelines.map((p) => (
                <div key={p.pipeline_name} className="space-y-1.5">
                  <div className="flex justify-between text-xs">
                    <span className="font-semibold text-slate-200">{p.label}</span>
                    <span className="font-mono text-slate-400">
                      R@5 {(p.recall_at_5 * 100).toFixed(1)}% · MRR {p.mrr.toFixed(3)} · Fault {(p.root_cause_top1_accuracy * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="grid grid-cols-3 gap-2">
                    <div className="h-2.5 rounded bg-[#0b0e14] overflow-hidden">
                      <div className="h-full bg-amber-500" style={{ width: `${p.recall_at_5 * 100}%` }} />
                    </div>
                    <div className="h-2.5 rounded bg-[#0b0e14] overflow-hidden">
                      <div className="h-full bg-sky-400" style={{ width: `${p.mrr * 100}%` }} />
                    </div>
                    <div className="h-2.5 rounded bg-[#0b0e14] overflow-hidden">
                      <div className="h-full bg-emerald-400" style={{ width: `${p.root_cause_top1_accuracy * 100}%` }} />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Full Metrics Table */}
          <div className="rounded-xl border border-[#1b2230] bg-[#11151d] overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#0b0e14] font-mono text-[11px] text-slate-400">
                <tr>
                  <th className="px-4 py-3">Pipeline</th>
                  <th className="px-4 py-3">R@1</th>
                  <th className="px-4 py-3">R@5</th>
                  <th className="px-4 py-3">MRR</th>
                  <th className="px-4 py-3">NDCG@5</th>
                  <th className="px-4 py-3">Fault Top-1</th>
                  <th className="px-4 py-3">Dispatch Acc</th>
                  <th className="px-4 py-3">Hazard Rec</th>
                  <th className="px-4 py-3">P50 (ms)</th>
                  <th className="px-4 py-3">P95 (ms)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1b2230] font-mono">
                {report.pipelines.map((p) => (
                  <tr key={p.pipeline_name} className="hover:bg-[#161c28]/50">
                    <td className="px-4 py-3 font-sans font-semibold text-white">{p.label}</td>
                    <td className="px-4 py-3">{p.recall_at_1.toFixed(3)}</td>
                    <td className="px-4 py-3 text-amber-300">{p.recall_at_5.toFixed(3)}</td>
                    <td className="px-4 py-3 text-sky-300">{p.mrr.toFixed(3)}</td>
                    <td className="px-4 py-3">{p.ndcg_at_5.toFixed(3)}</td>
                    <td className="px-4 py-3 text-emerald-300">{p.root_cause_top1_accuracy.toFixed(3)}</td>
                    <td className="px-4 py-3">{p.dispatch_routing_accuracy.toFixed(3)}</td>
                    <td className="px-4 py-3 text-red-300">{p.hazard_detection_recall.toFixed(3)}</td>
                    <td className="px-4 py-3">{p.p50_latency_ms.toFixed(2)}</td>
                    <td className="px-4 py-3">{p.p95_latency_ms.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
