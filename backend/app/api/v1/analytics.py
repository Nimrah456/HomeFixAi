"""Fleet operations analytics and telemetry summary endpoint."""

from collections import Counter
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import DispatchTicket, DocumentChunk, ManualDocument, TicketMessage
from app.schemas.evaluation import FleetAnalyticsResponse


router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/fleet", response_model=FleetAnalyticsResponse)
def get_fleet_analytics(request: Request, db: Session = Depends(get_db)):
    tickets = db.query(DispatchTicket).all()
    assistant_msgs = db.query(TicketMessage).filter(TicketMessage.role == "assistant").all()

    total = len(tickets)
    open_count = sum(1 for t in tickets if t.status in ("open", "in_progress"))
    dispatched_count = sum(1 for t in tickets if t.status == "dispatched")
    resolved_count = sum(1 for t in tickets if t.status in ("resolved", "closed"))

    self_resolve = sum(1 for t in tickets if t.dispatch_decision == "PARTS_AND_DIY_GUIDED")
    tech_dispatch = sum(1 for t in tickets if t.dispatch_decision == "DISPATCH_CERTIFIED_TECH")
    emergency = sum(1 for t in tickets if t.dispatch_decision == "EMERGENCY_SHUTOFF")

    costs = [t.estimated_cost_usd for t in tickets if t.estimated_cost_usd > 0]
    latencies = [m.latency_ms for m in assistant_msgs if m.latency_ms > 0]

    cat_counts = Counter(t.appliance_category for t in tickets)
    dec_counts = Counter(t.dispatch_decision for t in tickets)
    fault_counts = Counter(t.primary_cause for t in tickets if t.primary_cause)

    services = request.app.state.services
    return FleetAnalyticsResponse(
        total_tickets=total,
        open_tickets=open_count,
        dispatched_tickets=dispatched_count,
        resolved_tickets=resolved_count,
        self_resolve_count=self_resolve,
        tech_dispatch_count=tech_dispatch,
        emergency_shutoff_count=emergency,
        avg_estimated_cost_usd=round(sum(costs) / len(costs), 2) if costs else 0.0,
        avg_latency_ms=round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
        total_manuals=db.query(ManualDocument).count(),
        total_chunks=db.query(DocumentChunk).count(),
        graph_nodes=services.graph.graph.number_of_nodes(),
        graph_edges=services.graph.graph.number_of_edges(),
        category_breakdown=[{"category": k, "count": v} for k, v in cat_counts.most_common()],
        decision_breakdown=[{"decision": k, "count": v} for k, v in dec_counts.most_common()],
        top_faults=[{"fault": k, "count": v} for k, v in fault_counts.most_common(5)],
    )
