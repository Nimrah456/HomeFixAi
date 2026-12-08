"""Pydantic schemas for evaluation benchmarks and analytics."""

from datetime import datetime
from typing import Any
from pydantic import BaseModel


class PipelineBenchmarkMetrics(BaseModel):
    pipeline_name: str
    label: str
    dataset_size: int
    recall_at_1: float
    recall_at_3: float
    recall_at_5: float
    precision_at_3: float
    mrr: float
    ndcg_at_5: float
    root_cause_top1_accuracy: float
    root_cause_top3_accuracy: float
    dispatch_routing_accuracy: float
    hazard_detection_recall: float
    citation_grounding_rate: float
    faithfulness_score: float
    avg_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float


class BenchmarkReportResponse(BaseModel):
    run_id: str
    run_name: str
    dataset_version: str
    created_at: datetime
    pipelines: list[PipelineBenchmarkMetrics]
    summary_highlights: dict[str, Any]


class FleetAnalyticsResponse(BaseModel):
    total_tickets: int
    open_tickets: int
    dispatched_tickets: int
    resolved_tickets: int
    self_resolve_count: int
    tech_dispatch_count: int
    emergency_shutoff_count: int
    avg_estimated_cost_usd: float
    avg_latency_ms: float
    total_manuals: int
    total_chunks: int
    graph_nodes: int
    graph_edges: int
    category_breakdown: list[dict[str, Any]]
    decision_breakdown: list[dict[str, Any]]
    top_faults: list[dict[str, Any]]
