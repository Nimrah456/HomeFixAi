"""Causal Knowledge Graph exploration and query endpoints."""

from typing import Optional
from fastapi import APIRouter, Query, Request


router = APIRouter(prefix="/graph", tags=["knowledge-graph"])


@router.get("/overview")
def get_graph_overview(
    request: Request,
    category: Optional[str] = Query(default=None),
    limit_nodes: int = Query(default=48, ge=10, le=120),
):
    graph = request.app.state.services.graph
    return graph.export_subgraph(appliance_category=category, limit_nodes=limit_nodes)


@router.get("/query")
def query_causal_graph(
    request: Request,
    q: str = Query(..., min_length=2),
    category: Optional[str] = Query(default=None),
):
    graph = request.app.state.services.graph
    matches = graph.score_faults_for_query(query=q, appliance_category=category)
    fault_ids = [m["spec"].fault_id for m in matches[:4]]
    subgraph = graph.export_subgraph(appliance_category=category, fault_ids=fault_ids or None)
    return {
        "query": q,
        "matched_faults": [
            {
                "fault_id": m["spec"].fault_id,
                "name": m["spec"].name,
                "appliance_category": m["spec"].appliance_category,
                "subsystem": m["spec"].subsystem,
                "score": m["score"],
                "part_sku": m["spec"].part_sku,
                "part_name": m["spec"].part_name,
                "hazard_level": m["spec"].hazard_level,
            }
            for m in matches[:5]
        ],
        "subgraph": subgraph,
    }
