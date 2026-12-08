"use client";

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  Image as ImageIcon,
  Loader2,
  Mic,
  MicOff,
  RotateCcw,
  Send,
  Sparkles,
  Wrench,
} from "lucide-react";
import { api } from "@/lib/api";
import CausalGraphViewer from "@/components/CausalGraphViewer";
import DiagnosisPanel from "@/components/DiagnosisPanel";
import type { GraphPayload, TicketDetailResponse } from "@/lib/types";

const CATEGORIES = [
  "Auto-Detect",
  "Washing Machine",
  "Refrigerator",
  "Air Conditioner",
  "Dishwasher",
  "Microwave",
  "Oven",
];

const RETRIEVAL_MODES = [
  { id: "fieldpulse_full", label: "FieldPulse Hybrid+Graph+Rerank" },
  { id: "hybrid_rrf", label: "Hybrid Dense+BM25 (RRF)" },
  { id: "bm25_only", label: "BM25 Lexical Only" },
  { id: "baseline_dense", label: "Baseline Dense Only" },
];

const QUICK_SCENARIOS = [
  {
    label: "Bosch Dishwasher E24 Standing Water",
    category: "Dishwasher",
    brand: "Bosch",
    symptom: "Bosch dishwasher stops before draining, water stays in sump and error E24 flashes.",
  },
  {
    label: "Carrier AC Frozen Coil E4",
    category: "Air Conditioner",
    brand: "Carrier",
    symptom: "Air conditioner blowing warm air, indoor coil frozen solid with R410A label and code E4.",
  },
  {
    label: "Samsung Washer 4E Not Draining",
    category: "Washing Machine",
    brand: "Samsung",
    symptom: "Samsung front-load washer humming loudly, water trapped in drum, showing code 4E.",
  },
  {
    label: "GE Gas Oven Odor & Clicking",
    category: "Oven",
    brand: "GE",
    symptom: "Strong gas smell near GE range and bake burner keeps clicking without lighting.",
  },
];

export default function TriageWorkbenchPage() {
  const [ticketDetail, setTicketDetail] = useState<TicketDetailResponse | null>(null);
  const [graphData, setGraphData] = useState<GraphPayload | null>(null);

  const [category, setCategory] = useState("Auto-Detect");
  const [brand, setBrand] = useState("");
  const [modelNumber, setModelNumber] = useState("");
  const [retrievalMode, setRetrievalMode] = useState("fieldpulse_full");
  const [inputText, setInputText] = useState("");
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);

  useEffect(() => {
    if (ticketDetail?.ticket.id) {
      api.ticketGraph(ticketDetail.ticket.id).then(setGraphData).catch(() => null);
    }
  }, [ticketDetail?.ticket.id, ticketDetail?.snapshots.length]);

  const handleReset = () => {
    setTicketDetail(null);
    setGraphData(null);
    setInputText("");
    setImageFile(null);
    setErrorMsg(null);
  };

  const submitMessage = async (textOverride?: string, catOverride?: string, brandOverride?: string) => {
    const queryText = (textOverride ?? inputText).trim();
    if (!queryText && !imageFile) return;

    setIsSubmitting(true);
    setErrorMsg(null);

    try {
      let imageContext: string | undefined;
      if (imageFile) {
        const imgRes = await api.analyzeImage(imageFile);
        imageContext = imgRes.analysis;
      }

      const finalMsg = queryText || `Image uploaded for nameplate & fault inspection: ${imageContext}`;
      let detail: TicketDetailResponse;

      if (!ticketDetail) {
        const chosenCat = catOverride || category;
        const chosenBrand = brandOverride || brand || "Unknown";
        detail = await api.createTicket({
          title: finalMsg.slice(0, 72),
          appliance_category: chosenCat,
          brand: chosenBrand,
          model_number: modelNumber || "Unknown",
          initial_symptom: finalMsg,
        });
      } else {
        detail = await api.diagnoseTurn(ticketDetail.ticket.id, {
          message: finalMsg,
          retrieval_mode: retrievalMode,
          appliance_category: category !== "Auto-Detect" ? category : undefined,
          brand: brand || undefined,
          model_number: modelNumber || undefined,
          image_analysis_context: imageContext,
        });
      }

      setTicketDetail(detail);
      setInputText("");
      setImageFile(null);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to run diagnostic pipeline.");
    } finally {
      setIsSubmitting(false);
    }
  };

  const toggleVoiceRecording = async () => {
    if (isRecording && mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mimeType = MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "audio/mp4";
      const recorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = recorder;
      audioChunksRef.current = [];

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) audioChunksRef.current.push(e.data);
      };

      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(audioChunksRef.current, { type: mimeType });
        try {
          const res = await api.transcribeAudio(blob, mimeType.includes("webm") ? "webm" : "m4a");
          setInputText((prev) => (prev ? `${prev} ${res.text}` : res.text));
        } catch (err) {
          setErrorMsg(err instanceof Error ? err.message : "Voice transcription failed.");
        }
      };

      recorder.start();
      setIsRecording(true);
    } catch {
      setErrorMsg("Microphone access unavailable or denied.");
    }
  };

  const latestDiag = ticketDetail?.latest_diagnosis ?? null;

  return (
    <div className="p-4 lg:p-6 max-w-7xl mx-auto space-y-5">
      {/* Header Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1b2230] pb-4">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <Wrench className="w-5 h-5 text-amber-400" />
            <span>Multimodal Triage &amp; Dispatch Workbench</span>
          </h1>
          <p className="text-xs text-slate-400">
            Multi-turn causal diagnosis, safety hazard gating, spare-parts prediction, and manual provenance.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={retrievalMode}
            onChange={(e) => setRetrievalMode(e.target.value)}
            className="bg-[#11151d] border border-[#242e42] rounded-lg px-3 py-1.5 text-xs text-slate-200 font-mono"
            aria-label="Retrieval Mode"
          >
            {RETRIEVAL_MODES.map((m) => (
              <option key={m.id} value={m.id}>
                {m.label}
              </option>
            ))}
          </select>

          <button
            onClick={handleReset}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#11151d] hover:bg-[#1a202c] border border-[#242e42] text-xs text-slate-300"
          >
            <RotateCcw className="w-3.5 h-3.5" /> New Session
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="rounded-lg border border-red-500/40 bg-red-950/30 px-4 py-2.5 text-xs text-red-200">
          {errorMsg}
        </div>
      )}

      {/* Main Split Pane */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
        {/* Left: Intake & Conversation */}
        <div className="xl:col-span-7 space-y-4">
          {/* Appliance Metadata Bar */}
          <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4 grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-[10px] font-mono uppercase text-slate-400 mb-1">
                Appliance Category
              </label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full bg-[#0b0e14] border border-[#222b3d] rounded-lg px-2.5 py-2 text-xs text-white"
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[10px] font-mono uppercase text-slate-400 mb-1">
                Brand (Optional)
              </label>
              <input
                type="text"
                value={brand}
                onChange={(e) => setBrand(e.target.value)}
                placeholder="e.g. Bosch, Samsung, Carrier"
                className="w-full bg-[#0b0e14] border border-[#222b3d] rounded-lg px-2.5 py-2 text-xs text-white placeholder-slate-600"
              />
            </div>
            <div>
              <label className="block text-[10px] font-mono uppercase text-slate-400 mb-1">
                Model # (Optional)
              </label>
              <input
                type="text"
                value={modelNumber}
                onChange={(e) => setModelNumber(e.target.value)}
                placeholder="e.g. SHXM63W55N"
                className="w-full bg-[#0b0e14] border border-[#222b3d] rounded-lg px-2.5 py-2 text-xs text-white placeholder-slate-600 font-mono"
              />
            </div>
          </div>

          {/* Conversation Feed */}
          <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-4 min-h-[340px] max-h-[520px] overflow-y-auto space-y-4">
            {!ticketDetail ? (
              <div className="space-y-4 py-4">
                <div className="text-sm text-slate-300">
                  Describe an appliance fault, enter an error code, or upload a nameplate photo to start a tracked dispatch ticket.
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  {QUICK_SCENARIOS.map((sc) => (
                    <button
                      key={sc.label}
                      onClick={() => submitMessage(sc.symptom, sc.category, sc.brand)}
                      className="text-left rounded-lg border border-[#222b3d] bg-[#0b0e14] hover:border-amber-500/40 p-3 transition space-y-1"
                    >
                      <div className="text-xs font-semibold text-amber-400 flex items-center gap-1.5">
                        <Sparkles className="w-3.5 h-3.5" /> {sc.label}
                      </div>
                      <div className="text-[11px] text-slate-400 line-clamp-2">{sc.symptom}</div>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              ticketDetail.messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`flex flex-col ${msg.role === "user" ? "items-end" : "items-start"}`}
                >
                  <div
                    className={`max-w-[90%] rounded-xl px-4 py-3 text-xs leading-relaxed ${
                      msg.role === "user"
                        ? "bg-amber-500 text-slate-950 font-medium"
                        : "bg-[#0b0e14] border border-[#222b3d] text-slate-200"
                    }`}
                  >
                    {msg.role === "user" ? (
                      <p className="whitespace-pre-wrap">{msg.content}</p>
                    ) : (
                      <div className="prose prose-invert prose-xs max-w-none">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>

          {/* Targeted Follow-Up Chips */}
          {latestDiag && latestDiag.follow_up_questions.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {latestDiag.follow_up_questions.map((q, idx) => (
                <button
                  key={idx}
                  onClick={() => setInputText(q)}
                  className="text-[11px] text-left px-3 py-1.5 rounded-lg bg-[#11151d] hover:bg-[#18202c] border border-[#253046] text-sky-300 transition"
                >
                  ↳ {q}
                </button>
              ))}
            </div>
          )}

          {/* Multimodal Input Bar */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              submitMessage();
            }}
            className="rounded-xl border border-[#1b2230] bg-[#11151d] p-3 space-y-2.5"
          >
            {imageFile && (
              <div className="text-xs text-amber-300 font-mono flex items-center justify-between bg-[#0b0e14] px-3 py-1.5 rounded-lg">
                <span>Attached frame: {imageFile.name}</span>
                <button
                  type="button"
                  onClick={() => setImageFile(null)}
                  className="text-slate-400 hover:text-red-400"
                >
                  Remove
                </button>
              </div>
            )}

            <div className="flex items-center gap-2">
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => setImageFile(e.target.files?.[0] || null)}
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="p-2.5 rounded-lg bg-[#0b0e14] border border-[#222b3d] text-slate-300 hover:text-white"
                title="Upload nameplate or fault image"
              >
                <ImageIcon className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={toggleVoiceRecording}
                className={`p-2.5 rounded-lg border ${
                  isRecording
                    ? "bg-red-600 border-red-500 text-white animate-pulse"
                    : "bg-[#0b0e14] border-[#222b3d] text-slate-300 hover:text-white"
                }`}
                title="Record voice query"
              >
                {isRecording ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
              </button>

              <input
                type="text"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                placeholder="Enter symptoms, error codes (e.g. E24, 4E, SY EF), or follow-up observation..."
                className="flex-1 bg-[#0b0e14] border border-[#222b3d] rounded-lg px-3.5 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-amber-500"
              />

              <button
                type="submit"
                disabled={isSubmitting || (!inputText.trim() && !imageFile)}
                className="px-4 py-2.5 rounded-lg bg-amber-500 hover:bg-amber-400 disabled:opacity-50 text-slate-950 font-semibold text-xs flex items-center gap-1.5"
              >
                {isSubmitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                <span>Analyze</span>
              </button>
            </div>
          </form>

          {/* Causal Subgraph */}
          <CausalGraphViewer graph={graphData} />
        </div>

        {/* Right: Structured Diagnostic Telemetry */}
        <div className="xl:col-span-5">
          <DiagnosisPanel diagnosis={latestDiag} />
        </div>
      </div>
    </div>
  );
}
