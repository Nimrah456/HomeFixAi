"""Pydantic schemas for dispatch tickets, diagnostic snapshots, and multimodal triage."""

from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


class CreateTicketRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    appliance_category: str = Field(default="Auto-Detect", max_length=80)
    brand: str = Field(default="Unknown", max_length=80)
    model_number: str = Field(default="Unknown", max_length=120)
    initial_symptom: str = Field(..., min_length=3, max_length=4000)


class DiagnoseTurnRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    retrieval_mode: str = Field(default="fieldpulse_full")
    appliance_category: Optional[str] = None
    brand: Optional[str] = None
    model_number: Optional[str] = None
    image_analysis_context: Optional[str] = None


class UpdateTicketStatusRequest(BaseModel):
    status: str = Field(..., pattern="^(open|in_progress|dispatched|resolved|closed)$")


class RankedCause(BaseModel):
    fault_id: str
    name: str
    subsystem: str
    evidence_strength: str
    support_score: float
    confirmed_signals: list[str]
    uncertain_signals: list[str]
    evidence_summary: str
    safe_checks: list[str]
    requires_certified_tech: bool


class RecommendedPart(BaseModel):
    sku: str
    name: str
    estimated_cost_usd: float
    estimated_labor_minutes: int
    related_fault: str
    availability: str = "In Stock (Fleet Depot)"


class EvidenceCitation(BaseModel):
    chunk_id: str
    document_id: str
    document_title: str
    appliance_category: str
    brand: str
    page_number: int
    section_title: str
    snippet: str
    retrieval_score: float
    retrieval_channels: list[str]


class SafetyMandate(BaseModel):
    hazard_level: str
    hazards_detected: list[str]
    mandate_text: str
    block_diy_repair: bool


class TriageTraceStep(BaseModel):
    stage: str
    status: str
    summary: str
    duration_ms: float


class StructuredDiagnosis(BaseModel):
    appliance_category: str
    brand: str
    model_number: str
    error_codes: list[str]
    extracted_symptoms: list[str]
    severity: str
    dispatch_decision: str
    dispatch_rationale: str
    safety_mandate: SafetyMandate
    ranked_causes: list[RankedCause]
    recommended_parts: list[RecommendedPart]
    estimated_total_cost_usd: float
    estimated_repair_minutes: int
    follow_up_questions: list[str]
    evidence_citations: list[EvidenceCitation]
    triage_trace: list[TriageTraceStep]
    narrative_summary: str
    llm_provider_used: str
    retrieval_mode: str
    latency_ms: float


class TicketMessageResponse(BaseModel):
    id: str
    ticket_id: str
    role: str
    content: str
    attachments_json: list[dict[str, Any]]
    structured_payload_json: Optional[dict[str, Any]] = None
    latency_ms: float
    created_at: datetime

    model_config = {"from_attributes": True}


class DiagnosisSnapshotResponse(BaseModel):
    id: str
    ticket_id: str
    turn_number: int
    extracted_symptoms_json: list[str]
    ranked_causes_json: list[dict[str, Any]]
    recommended_parts_json: list[dict[str, Any]]
    follow_up_questions_json: list[str]
    evidence_citations_json: list[dict[str, Any]]
    triage_trace_json: list[dict[str, Any]]
    safety_mandate_json: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class DispatchTicketResponse(BaseModel):
    id: str
    title: str
    appliance_category: str
    brand: str
    model_number: str
    error_codes_json: list[str]
    status: str
    severity: str
    dispatch_decision: str
    primary_cause: Optional[str] = None
    evidence_strength: str
    hazard_level: str
    estimated_cost_usd: float
    estimated_minutes: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TicketDetailResponse(BaseModel):
    ticket: DispatchTicketResponse
    messages: list[TicketMessageResponse]
    snapshots: list[DiagnosisSnapshotResponse]
    latest_diagnosis: Optional[StructuredDiagnosis] = None
