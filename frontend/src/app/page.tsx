"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ArrowRight,
  BarChart3,
  BookOpen,
  Cpu,
  GitBranch,
  Layers,
  ShieldCheck,
  Wrench,
} from "lucide-react";
import { api } from "@/lib/api";
import type { BenchmarkReport, FleetAnalytics } from "@/lib/types";

const ARCHITECTURE_STAGES = [
  {
    step: "01",
    title: "Multimodal Intake",
    desc: "Text fault reports, nameplate OCR via Vision LLM, and voice-to-text transcription.",
    icon: Layers,
  },
  {
    step: "02",
    title: "Causal Knowledge Graph",
    desc: "NetworkX ontology linking Error Codes, Symptoms, Subsystems, Parts SKUs, and Hazard Classes.",
    icon: GitBranch,
  },
  {
    step: "03",
    title: "3-Way Hybrid RAG + Rerank",
    desc: "Dense SVD cosine + BM25Okapi + Graph traversal fused via RRF and multi-signal reranking.",
    icon: BookOpen,
  },
  {
    step: "04",
    title: "Safety Gate & Dispatch Router",
    desc: "Blocks lethal gas/HV/refrigerant DIY steps and routes P1–P4 tickets with parts & labor estimates.",
    icon: ShieldCheck,
  },
];

export default function LandingPage() {
  const [analytics, setAnalytics] = useState<FleetAnalytics | null>(null);
  const [benchmark, setBenchmark] = useState<BenchmarkReport | null>(null);

  useEffect(() => {
    api.fleetAnalytics().then(setAnalytics).catch(() => null);
    api.latestBenchmark().then(setBenchmark).catch(() => null);
  }, []);

  const fullPipeline = benchmark?.pipelines.find((p) => p.pipeline_name === "fieldpulse_full");
  const baselinePipeline = benchmark?.pipelines.find((p) => p.pipeline_name === "baseline_dense");

  return (
    <div className="p-6 lg:p-10 max-w-6xl mx-auto space-y-10">
      {/* Hero */}
      <section className="rounded-2xl border border-[#1b2230] bg-gradient-to-br from-[#11151d] via-[#0d1118] to-[#090b0f] p-8 lg:p-12 space-y-6 relative overflow-hidden">
        <div className="absolute -top-24 -right-24 w-72 h-72 bg-amber-500/10 rounded-full blur-3xl pointer-events-none" />

        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs font-mono">
          <Cpu className="w-3.5 h-3.5" />
          <span>REINVENTED FROM HOMEFIXAI · PRODUCTION DECISION INTELLIGENCE</span>
        </div>

        <div className="space-y-4 max-w-3xl">
          <h1 className="text-3xl lg:text-5xl font-bold tracking-tight text-white leading-tight">
            Autonomous Field-Service Triage &amp;{" "}
            <span className="text-amber-400">Causal Dispatch Intelligence</span>
          </h1>
          <p className="text-slate-300 text-base lg:text-lg leading-relaxed">
            FieldPulse AI replaces generic repair chatbots with a six-stage causal diagnostic engine:
            combining a component-failure Knowledge Graph, 3-way Hybrid RAG, safety hazard gating,
            and first-time-fix spare-parts prediction.
          </p>
        </div>

        <div className="flex flex-wrap gap-3 pt-2">
          <Link
            href="/triage"
            className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-semibold text-sm transition"
          >
            <Wrench className="w-4 h-4" />
            <span>Launch Triage Workbench</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-[#161c28] hover:bg-[#1e2636] text-slate-100 border border-[#283247] font-semibold text-sm transition"
          >
            <span>Open Fleet Dashboard</span>
          </Link>
          <Link
            href="/benchmarks"
            className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-transparent hover:bg-[#161c28] text-slate-300 border border-[#283247] font-medium text-sm transition"
          >
            <BarChart3 className="w-4 h-4 text-sky-400" />
            <span>Inspect Ablation Benchmarks</span>
          </Link>
        </div>
      </section>

      {/* Live Measured Telemetry Strip */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-5 space-y-1">
          <div className="text-xs font-mono text-slate-400">RECALL@5 (MEASURED)</div>
          <div className="text-2xl font-bold text-white font-mono">
            {fullPipeline ? `${(fullPipeline.recall_at_5 * 100).toFixed(1)}%` : "—"}
          </div>
          <div className="text-xs text-emerald-400">
            {fullPipeline && baselinePipeline
              ? `vs ${(baselinePipeline.recall_at_5 * 100).toFixed(1)}% dense baseline`
              : "Live benchmark metric"}
          </div>
        </div>

        <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-5 space-y-1">
          <div className="text-xs font-mono text-slate-400">FAULT TOP-1 ACCURACY</div>
          <div className="text-2xl font-bold text-amber-400 font-mono">
            {fullPipeline ? `${(fullPipeline.root_cause_top1_accuracy * 100).toFixed(1)}%` : "—"}
          </div>
          <div className="text-xs text-slate-400">
            {fullPipeline
              ? `Dispatch acc ${(fullPipeline.dispatch_routing_accuracy * 100).toFixed(1)}%`
              : "Causal graph ranking"}
          </div>
        </div>

        <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-5 space-y-1">
          <div className="text-xs font-mono text-slate-400">P95 TRIAGE LATENCY</div>
          <div className="text-2xl font-bold text-sky-400 font-mono">
            {fullPipeline ? `${fullPipeline.p95_latency_ms.toFixed(1)} ms` : "—"}
          </div>
          <div className="text-xs text-slate-400">Local hybrid+graph pipeline</div>
        </div>

        <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-5 space-y-1">
          <div className="text-xs font-mono text-slate-400">KNOWLEDGE GRAPH</div>
          <div className="text-2xl font-bold text-white font-mono">
            {analytics ? `${analytics.graph_nodes}N / ${analytics.graph_edges}E` : "—"}
          </div>
          <div className="text-xs text-slate-400">
            {analytics ? `${analytics.total_manuals} manuals · ${analytics.total_chunks} clauses` : "Loading corpus"}
          </div>
        </div>
      </section>

      {/* Architecture Stages */}
      <section className="space-y-4">
        <h2 className="text-lg font-bold text-white">End-to-End Decision Architecture</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {ARCHITECTURE_STAGES.map((stage) => {
            const Icon = stage.icon;
            return (
              <div
                key={stage.step}
                className="rounded-xl border border-[#1b2230] bg-[#11151d] p-5 space-y-3"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs text-amber-400 font-bold">STAGE {stage.step}</span>
                  <Icon className="w-4 h-4 text-slate-400" />
                </div>
                <div className="font-semibold text-white text-sm">{stage.title}</div>
                <p className="text-xs text-slate-400 leading-relaxed">{stage.desc}</p>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
