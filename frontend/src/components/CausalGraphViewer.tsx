"use client";

import type { GraphPayload } from "@/lib/types";

const NODE_COLORS: Record<string, string> = {
  ErrorCode: "#38bdf8",
  Symptom: "#a855f7",
  Subsystem: "#64748b",
  ApplianceCategory: "#94a3b8",
  FailureMode: "#f59e0b",
  PartSKU: "#10b981",
  SafetyHazard: "#ef4444",
};

const COLUMN_ORDER: Record<string, number> = {
  ErrorCode: 0,
  Symptom: 0,
  ApplianceCategory: 0,
  Subsystem: 1,
  FailureMode: 2,
  PartSKU: 3,
  SafetyHazard: 3,
};

export default function CausalGraphViewer({ graph }: { graph: GraphPayload | null }) {
  if (!graph || graph.nodes.length === 0) {
    return (
      <div className="rounded-xl border border-[#1b2230] bg-[#0d1118] p-6 text-center text-xs text-slate-500">
        No causal graph nodes matched yet. Submit a symptom or error code to visualize causal paths.
      </div>
    );
  }

  const columns: Record<number, Array<{ id: string; label: string; node_type: string }>> = {
    0: [],
    1: [],
    2: [],
    3: [],
  };

  for (const node of graph.nodes.slice(0, 28)) {
    const col = COLUMN_ORDER[node.node_type] ?? 2;
    columns[col].push(node);
  }

  const width = 760;
  const maxRows = Math.max(...Object.values(columns).map((c) => c.length), 1);
  const height = Math.max(260, maxRows * 52 + 48);
  const colX = [95, 285, 480, 665];

  const coords: Record<string, { x: number; y: number }> = {};
  Object.entries(columns).forEach(([colIdxStr, nodes]) => {
    const colIdx = Number(colIdxStr);
    const stepY = height / (nodes.length + 1);
    nodes.forEach((node, idx) => {
      coords[node.id] = { x: colX[colIdx], y: stepY * (idx + 1) };
    });
  });

  return (
    <div className="rounded-xl border border-[#1b2230] bg-[#0d1118] p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-xs font-semibold text-slate-200">
          Causal Component-Failure Subgraph ({graph.nodes.length} nodes · {graph.edges.length} edges)
        </div>
        <div className="flex flex-wrap gap-2 text-[10px] font-mono">
          {[
            ["ErrorCode", "#38bdf8"],
            ["Symptom", "#a855f7"],
            ["FailureMode", "#f59e0b"],
            ["PartSKU", "#10b981"],
            ["SafetyHazard", "#ef4444"],
          ].map(([label, color]) => (
            <span key={label} className="inline-flex items-center gap-1 text-slate-400">
              <span className="w-2 h-2 rounded-full" style={{ backgroundColor: color }} />
              {label}
            </span>
          ))}
        </div>
      </div>

      <div className="overflow-x-auto">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full min-w-[600px] h-auto">
          {graph.edges.map((edge, idx) => {
            const s = coords[edge.source];
            const t = coords[edge.target];
            if (!s || !t) return null;
            return (
              <line
                key={`${edge.source}-${edge.target}-${idx}`}
                x1={s.x}
                y1={s.y}
                x2={t.x}
                y2={t.y}
                stroke="#334155"
                strokeWidth={1.4}
                strokeOpacity={0.75}
              />
            );
          })}

          {graph.nodes.slice(0, 28).map((node) => {
            const pos = coords[node.id];
            if (!pos) return null;
            const color = NODE_COLORS[node.node_type] || "#94a3b8";
            const shortLabel =
              node.label.length > 26 ? `${node.label.slice(0, 24)}…` : node.label;
            return (
              <g key={node.id} transform={`translate(${pos.x}, ${pos.y})`}>
                <rect
                  x={-84}
                  y={-15}
                  width={168}
                  height={30}
                  rx={6}
                  fill="#111827"
                  stroke={color}
                  strokeWidth={1.4}
                />
                <circle cx={-72} cy={0} r={3.5} fill={color} />
                <text
                  x={-62}
                  y={3.5}
                  fill="#e2e8f0"
                  fontSize="10"
                  fontFamily="ui-monospace, monospace"
                >
                  {shortLabel}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
