export interface HealthStatus {
  status: string;
  app: string;
  version: string;
  database_connected: boolean;
  llm_provider: string;
  manuals_indexed: number;
  chunks_indexed: number;
  graph_nodes: number;
  graph_edges: number;
}

export interface RankedCause {
  fault_id: string;
  name: string;
  subsystem: string;
  evidence_strength: string;
  support_score: number;
  confirmed_signals: string[];
  uncertain_signals: string[];
  evidence_summary: string;
  safe_checks: string[];
  requires_certified_tech: boolean;
}

export interface RecommendedPart {
  sku: string;
  name: string;
  estimated_cost_usd: number;
  estimated_labor_minutes: number;
  related_fault: string;
  availability: string;
}

export interface EvidenceCitation {
  chunk_id: string;
  document_id: string;
  document_title: string;
  appliance_category: string;
  brand: string;
  page_number: number;
  section_title: string;
  snippet: string;
  retrieval_score: number;
  retrieval_channels: string[];
}

export interface SafetyMandate {
  hazard_level: string;
  hazards_detected: string[];
  mandate_text: string;
  block_diy_repair: boolean;
}

export interface TriageTraceStep {
  stage: string;
  status: string;
  summary: string;
  duration_ms: number;
}

export interface StructuredDiagnosis {
  appliance_category: string;
  brand: string;
  model_number: string;
  error_codes: string[];
  extracted_symptoms: string[];
  severity: string;
  dispatch_decision: string;
  dispatch_rationale: string;
  safety_mandate: SafetyMandate;
  ranked_causes: RankedCause[];
  recommended_parts: RecommendedPart[];
  estimated_total_cost_usd: number;
  estimated_repair_minutes: number;
  follow_up_questions: string[];
  evidence_citations: EvidenceCitation[];
  triage_trace: TriageTraceStep[];
  narrative_summary: string;
  llm_provider_used: string;
  retrieval_mode: string;
  latency_ms: number;
}

export interface DispatchTicket {
  id: string;
  title: string;
  appliance_category: string;
  brand: string;
  model_number: string;
  error_codes_json: string[];
  status: string;
  severity: string;
  dispatch_decision: string;
  primary_cause: string | null;
  evidence_strength: string;
  hazard_level: string;
  estimated_cost_usd: number;
  estimated_minutes: number;
  created_at: string;
  updated_at: string;
}

export interface TicketMessage {
  id: string;
  ticket_id: string;
  role: "user" | "assistant";
  content: string;
  structured_payload_json?: StructuredDiagnosis | null;
  latency_ms: number;
  created_at: string;
}

export interface TicketDetailResponse {
  ticket: DispatchTicket;
  messages: TicketMessage[];
  snapshots: Array<{
    id: string;
    turn_number: number;
    extracted_symptoms_json: string[];
    ranked_causes_json: RankedCause[];
    recommended_parts_json: RecommendedPart[];
    follow_up_questions_json: string[];
    evidence_citations_json: EvidenceCitation[];
    triage_trace_json: TriageTraceStep[];
    safety_mandate_json: SafetyMandate;
    created_at: string;
  }>;
  latest_diagnosis: StructuredDiagnosis | null;
}

export interface ManualDocument {
  id: string;
  title: string;
  appliance_category: string;
  brand: string;
  model_pattern: string;
  filename: string;
  source_license: string;
  page_count: number;
  chunk_count: number;
  status: string;
  created_at: string;
}

export interface DocumentChunk {
  id: string;
  document_id: string;
  chunk_index: number;
  page_number: number;
  section_title: string;
  content: string;
  metadata_json: Record<string, unknown>;
}

export interface GraphPayload {
  total_graph_nodes: number;
  total_graph_edges: number;
  nodes: Array<{ id: string; label: string; node_type: string }>;
  edges: Array<{ source: string; target: string; relation: string; weight: number }>;
}

export interface PipelineBenchmarkMetrics {
  pipeline_name: string;
  label: string;
  dataset_size: number;
  recall_at_1: number;
  recall_at_3: number;
  recall_at_5: number;
  precision_at_3: number;
  mrr: number;
  ndcg_at_5: number;
  root_cause_top1_accuracy: number;
  root_cause_top3_accuracy: number;
  dispatch_routing_accuracy: number;
  hazard_detection_recall: number;
  citation_grounding_rate: number;
  faithfulness_score: number;
  avg_latency_ms: number;
  p50_latency_ms: number;
  p95_latency_ms: number;
}

export interface BenchmarkReport {
  run_id: string;
  run_name: string;
  dataset_version: string;
  created_at: string;
  pipelines: PipelineBenchmarkMetrics[];
  summary_highlights: Record<string, number>;
}

export interface FleetAnalytics {
  total_tickets: number;
  open_tickets: number;
  dispatched_tickets: number;
  resolved_tickets: number;
  self_resolve_count: number;
  tech_dispatch_count: number;
  emergency_shutoff_count: number;
  avg_estimated_cost_usd: number;
  avg_latency_ms: number;
  total_manuals: number;
  total_chunks: number;
  graph_nodes: number;
  graph_edges: number;
  category_breakdown: Array<{ category: string; count: number }>;
  decision_breakdown: Array<{ decision: string; count: number }>;
  top_faults: Array<{ fault: string; count: number }>;
}

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  organization: string;
  role: string;
  created_at: string;
}
