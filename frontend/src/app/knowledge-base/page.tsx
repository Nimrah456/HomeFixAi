"use client";

import { useCallback, useEffect, useState } from "react";
import { BookOpen, Eye, Loader2, Search, Trash2, Upload } from "lucide-react";
import { api } from "@/lib/api";
import CausalGraphViewer from "@/components/CausalGraphViewer";
import type { DocumentChunk, GraphPayload, ManualDocument } from "@/lib/types";

export default function KnowledgeBasePage() {
  const [manuals, setManuals] = useState<ManualDocument[]>([]);
  const [graph, setGraph] = useState<GraphPayload | null>(null);
  const [selectedDoc, setSelectedDoc] = useState<ManualDocument | null>(null);
  const [chunks, setChunks] = useState<DocumentChunk[]>([]);

  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("Auto-Detect");
  const [brand, setBrand] = useState("Generic");
  const [uploading, setUploading] = useState(false);

  const [clauseQuery, setClauseQuery] = useState("E24 dishwasher standing water");
  const [clauseHits, setClauseHits] = useState<
    Array<{
      chunk_id: string;
      document_title: string;
      page_number: number;
      section_title: string;
      content: string;
      score: number;
      channels: string[];
    }>
  >([]);

  const refresh = useCallback(() => {
    api.listManuals().then(setManuals);
    api.graphOverview().then(setGraph).catch(() => null);
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!uploadFile) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", uploadFile);
      fd.append("title", title || uploadFile.name);
      fd.append("appliance_category", category);
      fd.append("brand", brand);
      await api.uploadManual(fd);
      setUploadFile(null);
      setTitle("");
      refresh();
    } finally {
      setUploading(false);
    }
  };

  const inspectDoc = async (doc: ManualDocument) => {
    setSelectedDoc(doc);
    const res = await api.getManualChunks(doc.id);
    setChunks(res.chunks);
  };

  const runClauseSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!clauseQuery.trim()) return;
    const res = await api.searchClauses(clauseQuery, "fieldpulse_full");
    setClauseHits(res.results);
  };

  return (
    <div className="p-6 lg:p-8 max-w-6xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <BookOpen className="w-5 h-5 text-amber-400" />
          <span>Technical Knowledge Base &amp; Causal Graph</span>
        </h1>
        <p className="text-xs text-slate-400">
          Upload PDF/Markdown/Text OEM manuals, inspect indexed clauses, and test 3-way hybrid clause retrieval.
        </p>
      </div>

      {/* Upload Form */}
      <form
        onSubmit={handleUpload}
        className="rounded-xl border border-[#1b2230] bg-[#11151d] p-5 grid grid-cols-1 md:grid-cols-6 gap-3 items-end"
      >
        <div className="md:col-span-2">
          <label className="block text-[10px] font-mono uppercase text-slate-400 mb-1">
            Manual File (.pdf, .md, .txt)
          </label>
          <input
            type="file"
            accept=".pdf,.md,.txt"
            onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
            className="w-full text-xs text-slate-300 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:bg-amber-500/20 file:text-amber-300"
          />
        </div>
        <div>
          <label className="block text-[10px] font-mono uppercase text-slate-400 mb-1">Title</label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Manual Title"
            className="w-full bg-[#0b0e14] border border-[#222b3d] rounded-lg px-3 py-2 text-xs text-white"
          />
        </div>
        <div>
          <label className="block text-[10px] font-mono uppercase text-slate-400 mb-1">Brand</label>
          <input
            type="text"
            value={brand}
            onChange={(e) => setBrand(e.target.value)}
            placeholder="Brand"
            className="w-full bg-[#0b0e14] border border-[#222b3d] rounded-lg px-3 py-2 text-xs text-white"
          />
        </div>
        <div>
          <label className="block text-[10px] font-mono uppercase text-slate-400 mb-1">Category</label>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="w-full bg-[#0b0e14] border border-[#222b3d] rounded-lg px-3 py-2 text-xs text-white"
          >
            {["Auto-Detect", "Washing Machine", "Refrigerator", "Air Conditioner", "Dishwasher", "Microwave", "Oven"].map(
              (c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              )
            )}
          </select>
        </div>
        <button
          type="submit"
          disabled={!uploadFile || uploading}
          className="px-4 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 disabled:opacity-50 text-slate-950 font-semibold text-xs inline-flex items-center justify-center gap-1.5"
        >
          {uploading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
          <span>Ingest Manual</span>
        </button>
      </form>

      {/* Indexed Manuals */}
      <div className="rounded-xl border border-[#1b2230] bg-[#11151d] overflow-hidden">
        <div className="px-5 py-3.5 border-b border-[#1b2230] text-sm font-bold text-white">
          Indexed Manuals ({manuals.length})
        </div>
        <div className="divide-y divide-[#1b2230]">
          {manuals.map((doc) => (
            <div key={doc.id} className="px-5 py-3.5 flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="text-xs font-semibold text-white">{doc.title}</div>
                <div className="text-[11px] text-slate-400 font-mono">
                  {doc.appliance_category} · {doc.brand} · {doc.page_count} pages · {doc.chunk_count} chunks ·{" "}
                  <span className="text-emerald-400">{doc.status}</span>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => inspectDoc(doc)}
                  className="px-3 py-1.5 rounded-lg bg-[#0b0e14] border border-[#222b3d] text-xs text-slate-200 hover:border-sky-500/40 inline-flex items-center gap-1.5"
                >
                  <Eye className="w-3.5 h-3.5 text-sky-400" /> Chunks
                </button>
                <button
                  onClick={async () => {
                    await api.deleteManual(doc.id);
                    if (selectedDoc?.id === doc.id) setSelectedDoc(null);
                    refresh();
                  }}
                  className="p-1.5 rounded-lg bg-[#0b0e14] border border-[#222b3d] text-slate-400 hover:text-red-400"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {selectedDoc && (
        <div className="rounded-xl border border-sky-500/30 bg-[#0d1118] p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-sky-300">
              Chunks in {selectedDoc.title} ({chunks.length})
            </h2>
            <button onClick={() => setSelectedDoc(null)} className="text-xs text-slate-400 hover:text-white">
              Close
            </button>
          </div>
          <div className="max-h-72 overflow-y-auto space-y-2">
            {chunks.map((ch) => (
              <div key={ch.id} className="rounded-lg bg-[#11151d] border border-[#1b2230] p-3 text-xs space-y-1">
                <div className="font-mono text-[11px] text-amber-300">
                  Page {ch.page_number} · {ch.section_title}
                </div>
                <p className="text-slate-300 whitespace-pre-wrap">{ch.content}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Hybrid Clause Search Sandbox */}
      <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-5 space-y-4">
        <div className="text-sm font-bold text-white">Hybrid Clause Retrieval Inspector</div>
        <form onSubmit={runClauseSearch} className="flex gap-2">
          <input
            type="text"
            value={clauseQuery}
            onChange={(e) => setClauseQuery(e.target.value)}
            className="flex-1 bg-[#0b0e14] border border-[#222b3d] rounded-lg px-3.5 py-2 text-xs text-white"
            placeholder="Query clauses by symptom, error code, or SKU..."
          />
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold text-xs inline-flex items-center gap-1.5"
          >
            <Search className="w-3.5 h-3.5" /> Search
          </button>
        </form>
        {clauseHits.length > 0 && (
          <div className="space-y-2">
            {clauseHits.map((hit) => (
              <div key={hit.chunk_id} className="rounded-lg bg-[#0b0e14] border border-[#222b3d] p-3 text-xs space-y-1">
                <div className="flex justify-between font-mono text-[11px] text-sky-300">
                  <span>
                    {hit.document_title} (p.{hit.page_number})
                  </span>
                  <span>
                    score {hit.score.toFixed(3)} · {hit.channels.join("+")}
                  </span>
                </div>
                <div className="text-slate-300">{hit.content}</div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Full Causal Knowledge Graph Overview */}
      <CausalGraphViewer graph={graph} />
    </div>
  );
}
