"""Dispatch tickets, multi-turn diagnostic triage, SSE streaming, and causal subgraph endpoints."""

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_optional
from app.db.database import get_db
from app.db.models import DiagnosisSnapshot, DispatchTicket, TicketMessage, User
from app.schemas.tickets import (
    CreateTicketRequest,
    DiagnoseTurnRequest,
    DispatchTicketResponse,
    StructuredDiagnosis,
    TicketDetailResponse,
    TicketMessageResponse,
    DiagnosisSnapshotResponse,
    UpdateTicketStatusRequest,
)


router = APIRouter(prefix="/tickets", tags=["tickets"])


def _persist_diagnosis_turn(
    db: Session,
    ticket: DispatchTicket,
    user_message: str,
    diag: StructuredDiagnosis,
    attachments: list[dict] | None = None,
) -> tuple[TicketMessage, TicketMessage, DiagnosisSnapshot]:
    user_msg = TicketMessage(
        ticket_id=ticket.id,
        role="user",
        content=user_message,
        attachments_json=attachments or [],
    )
    db.add(user_msg)

    assistant_msg = TicketMessage(
        ticket_id=ticket.id,
        role="assistant",
        content=diag.narrative_summary,
        structured_payload_json=diag.model_dump(),
        latency_ms=diag.latency_ms,
    )
    db.add(assistant_msg)

    turn_num = db.query(DiagnosisSnapshot).filter(DiagnosisSnapshot.ticket_id == ticket.id).count() + 1
    snapshot = DiagnosisSnapshot(
        ticket_id=ticket.id,
        turn_number=turn_num,
        extracted_symptoms_json=diag.extracted_symptoms,
        ranked_causes_json=[rc.model_dump() for rc in diag.ranked_causes],
        recommended_parts_json=[rp.model_dump() for rp in diag.recommended_parts],
        follow_up_questions_json=diag.follow_up_questions,
        evidence_citations_json=[ec.model_dump() for ec in diag.evidence_citations],
        triage_trace_json=[ts.model_dump() for ts in diag.triage_trace],
        safety_mandate_json=diag.safety_mandate.model_dump(),
    )
    db.add(snapshot)

    ticket.appliance_category = diag.appliance_category
    ticket.brand = diag.brand
    ticket.model_number = diag.model_number
    ticket.error_codes_json = diag.error_codes
    ticket.severity = diag.severity
    ticket.dispatch_decision = diag.dispatch_decision
    ticket.primary_cause = diag.ranked_causes[0].name if diag.ranked_causes else ticket.primary_cause
    ticket.evidence_strength = (
        diag.ranked_causes[0].evidence_strength if diag.ranked_causes else "Insufficient Evidence"
    )
    ticket.hazard_level = diag.safety_mandate.hazard_level
    ticket.estimated_cost_usd = diag.estimated_total_cost_usd
    ticket.estimated_minutes = diag.estimated_repair_minutes
    if diag.dispatch_decision in ("DISPATCH_CERTIFIED_TECH", "EMERGENCY_SHUTOFF"):
        ticket.status = "dispatched"
    elif ticket.status == "open":
        ticket.status = "in_progress"

    db.commit()
    db.refresh(ticket)
    db.refresh(user_msg)
    db.refresh(assistant_msg)
    db.refresh(snapshot)
    return user_msg, assistant_msg, snapshot


@router.get("", response_model=list[DispatchTicketResponse])
def list_tickets(
    category: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    q: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(DispatchTicket)
    if category and category not in ("All", ""):
        query = query.filter(DispatchTicket.appliance_category == category)
    if status_filter and status_filter not in ("All", ""):
        query = query.filter(DispatchTicket.status == status_filter)
    if q:
        like_term = f"%{q.strip()}%"
        query = query.filter(
            (DispatchTicket.title.ilike(like_term))
            | (DispatchTicket.brand.ilike(like_term))
            | (DispatchTicket.primary_cause.ilike(like_term))
        )
    tickets = query.order_by(DispatchTicket.updated_at.desc()).limit(100).all()
    return [DispatchTicketResponse.model_validate(t) for t in tickets]


@router.post("", response_model=TicketDetailResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: CreateTicketRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    services = request.app.state.services
    diag = services.engine.diagnose(
        user_message=payload.initial_symptom,
        appliance_category=payload.appliance_category,
        brand=payload.brand,
        model_number=payload.model_number,
    )

    ticket = DispatchTicket(
        user_id=current_user.id if current_user else None,
        title=payload.title.strip(),
        appliance_category=diag.appliance_category,
        brand=diag.brand,
        model_number=diag.model_number,
        error_codes_json=diag.error_codes,
        severity=diag.severity,
        dispatch_decision=diag.dispatch_decision,
        primary_cause=diag.ranked_causes[0].name if diag.ranked_causes else None,
        evidence_strength=diag.ranked_causes[0].evidence_strength if diag.ranked_causes else "Pending",
        hazard_level=diag.safety_mandate.hazard_level,
        estimated_cost_usd=diag.estimated_total_cost_usd,
        estimated_minutes=diag.estimated_repair_minutes,
    )
    db.add(ticket)
    db.flush()

    _persist_diagnosis_turn(db, ticket, payload.initial_symptom, diag)
    return get_ticket_detail(ticket.id, db)


@router.get("/{ticket_id}", response_model=TicketDetailResponse)
def get_ticket_detail(ticket_id: str, db: Session = Depends(get_db)):
    ticket = db.query(DispatchTicket).filter(DispatchTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dispatch ticket not found.")

    messages = (
        db.query(TicketMessage)
        .filter(TicketMessage.ticket_id == ticket.id)
        .order_by(TicketMessage.created_at)
        .all()
    )
    snapshots = (
        db.query(DiagnosisSnapshot)
        .filter(DiagnosisSnapshot.ticket_id == ticket.id)
        .order_by(DiagnosisSnapshot.turn_number)
        .all()
    )

    latest_diag = None
    for msg in reversed(messages):
        if msg.role == "assistant" and msg.structured_payload_json:
            latest_diag = StructuredDiagnosis.model_validate(msg.structured_payload_json)
            break

    return TicketDetailResponse(
        ticket=DispatchTicketResponse.model_validate(ticket),
        messages=[TicketMessageResponse.model_validate(m) for m in messages],
        snapshots=[DiagnosisSnapshotResponse.model_validate(s) for s in snapshots],
        latest_diagnosis=latest_diag,
    )


@router.post("/{ticket_id}/diagnose", response_model=TicketDetailResponse)
def diagnose_ticket_turn(
    ticket_id: str,
    payload: DiagnoseTurnRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    ticket = db.query(DispatchTicket).filter(DispatchTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dispatch ticket not found.")

    history = [
        m.content
        for m in db.query(TicketMessage)
        .filter(TicketMessage.ticket_id == ticket.id, TicketMessage.role == "user")
        .order_by(TicketMessage.created_at)
        .all()
    ]

    services = request.app.state.services
    diag = services.engine.diagnose(
        user_message=payload.message,
        history_messages=history,
        retrieval_mode=payload.retrieval_mode,
        appliance_category=payload.appliance_category or ticket.appliance_category,
        brand=payload.brand or ticket.brand,
        model_number=payload.model_number or ticket.model_number,
        image_analysis_context=payload.image_analysis_context,
    )

    _persist_diagnosis_turn(db, ticket, payload.message, diag)
    return get_ticket_detail(ticket.id, db)


@router.post("/{ticket_id}/diagnose/stream")
def diagnose_ticket_stream(
    ticket_id: str,
    payload: DiagnoseTurnRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Server-Sent Events endpoint emitting stage-by-stage triage trace and final structured diagnosis."""
    ticket = db.query(DispatchTicket).filter(DispatchTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dispatch ticket not found.")

    history = [
        m.content
        for m in db.query(TicketMessage)
        .filter(TicketMessage.ticket_id == ticket.id, TicketMessage.role == "user")
        .order_by(TicketMessage.created_at)
        .all()
    ]
    services = request.app.state.services
    diag = services.engine.diagnose(
        user_message=payload.message,
        history_messages=history,
        retrieval_mode=payload.retrieval_mode,
        appliance_category=payload.appliance_category or ticket.appliance_category,
        brand=payload.brand or ticket.brand,
        model_number=payload.model_number or ticket.model_number,
        image_analysis_context=payload.image_analysis_context,
    )
    _persist_diagnosis_turn(db, ticket, payload.message, diag)

    def event_generator():
        for step in diag.triage_trace:
            yield f"event: trace\ndata: {json.dumps(step.model_dump())}\n\n"
        yield f"event: diagnosis\ndata: {json.dumps(diag.model_dump())}\n\n"
        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.patch("/{ticket_id}/status", response_model=DispatchTicketResponse)
def update_ticket_status(
    ticket_id: str,
    payload: UpdateTicketStatusRequest,
    db: Session = Depends(get_db),
):
    ticket = db.query(DispatchTicket).filter(DispatchTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dispatch ticket not found.")
    ticket.status = payload.status
    db.commit()
    db.refresh(ticket)
    return DispatchTicketResponse.model_validate(ticket)


@router.delete("/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(ticket_id: str, db: Session = Depends(get_db)):
    ticket = db.query(DispatchTicket).filter(DispatchTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dispatch ticket not found.")
    db.delete(ticket)
    db.commit()


@router.get("/{ticket_id}/graph")
def get_ticket_causal_graph(ticket_id: str, request: Request, db: Session = Depends(get_db)):
    ticket = db.query(DispatchTicket).filter(DispatchTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dispatch ticket not found.")
    latest_snapshot = (
        db.query(DiagnosisSnapshot)
        .filter(DiagnosisSnapshot.ticket_id == ticket.id)
        .order_by(DiagnosisSnapshot.turn_number.desc())
        .first()
    )
    fault_ids = (
        [c["fault_id"] for c in latest_snapshot.ranked_causes_json if "fault_id" in c]
        if latest_snapshot
        else []
    )
    services = request.app.state.services
    return services.graph.export_subgraph(
        appliance_category=ticket.appliance_category,
        fault_ids=fault_ids or None,
    )
