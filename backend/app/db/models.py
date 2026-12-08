"""SQLAlchemy 2.0 ORM models for FieldPulse AI."""

from datetime import datetime, timezone
import uuid
from typing import Any, Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    organization: Mapped[str] = mapped_column(String(120), default="FieldPulse Fleet Ops")
    role: Mapped[str] = mapped_column(String(32), default="dispatcher")
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    tickets: Mapped[list["DispatchTicket"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )


class ManualDocument(Base):
    __tablename__ = "manual_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    appliance_category: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    brand: Mapped[str] = mapped_column(String(80), default="Generic", index=True)
    model_pattern: Mapped[str] = mapped_column(String(120), default="*")
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    source_license: Mapped[str] = mapped_column(String(120), default="OEM Technical Reference")
    page_count: Mapped[int] = mapped_column(Integer, default=1)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    uploaded_by: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    chunks: Mapped[list["DocumentChunk"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    document_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("manual_documents.id", ondelete="CASCADE"), index=True
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    page_number: Mapped[int] = mapped_column(Integer, default=1)
    section_title: Mapped[str] = mapped_column(String(200), default="General")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    document: Mapped["ManualDocument"] = relationship(back_populates="chunks")


class DispatchTicket(Base):
    __tablename__ = "dispatch_tickets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    appliance_category: Mapped[str] = mapped_column(String(80), index=True, default="Unknown")
    brand: Mapped[str] = mapped_column(String(80), default="Unknown")
    model_number: Mapped[str] = mapped_column(String(120), default="Unknown")
    error_codes_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(32), default="open", index=True)
    severity: Mapped[str] = mapped_column(String(16), default="P3")
    dispatch_decision: Mapped[str] = mapped_column(String(48), default="NEEDS_CLARIFICATION")
    primary_cause: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    evidence_strength: Mapped[str] = mapped_column(String(48), default="Pending Analysis")
    hazard_level: Mapped[str] = mapped_column(String(32), default="NONE")
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    owner: Mapped[Optional["User"]] = relationship(back_populates="tickets")
    messages: Mapped[list["TicketMessage"]] = relationship(
        back_populates="ticket", cascade="all, delete-orphan", order_by="TicketMessage.created_at"
    )
    snapshots: Mapped[list["DiagnosisSnapshot"]] = relationship(
        back_populates="ticket", cascade="all, delete-orphan", order_by="DiagnosisSnapshot.turn_number"
    )


class TicketMessage(Base):
    __tablename__ = "ticket_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    ticket_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("dispatch_tickets.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(24), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    attachments_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    structured_payload_json: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    ticket: Mapped["DispatchTicket"] = relationship(back_populates="messages")


class DiagnosisSnapshot(Base):
    __tablename__ = "diagnosis_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    ticket_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("dispatch_tickets.id", ondelete="CASCADE"), index=True
    )
    turn_number: Mapped[int] = mapped_column(Integer, default=1)
    extracted_symptoms_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    ranked_causes_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    recommended_parts_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    follow_up_questions_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    evidence_citations_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    triage_trace_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    safety_mandate_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    ticket: Mapped["DispatchTicket"] = relationship(back_populates="snapshots")


class BenchmarkRun(Base):
    __tablename__ = "benchmark_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    run_name: Mapped[str] = mapped_column(String(120), nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(40), default="v1.0")
    config_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    comparison_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
