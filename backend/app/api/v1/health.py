"""Health and system readiness endpoints."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.database import get_db
from app.db.models import DocumentChunk, ManualDocument


router = APIRouter(tags=["health"])


@router.get("/health")
@router.get("/api/v1/health")
def health_check(request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    services = request.app.state.services
    manual_count = db.query(ManualDocument).count()
    chunk_count = db.query(DocumentChunk).count()

    return {
        "status": "healthy" if db_ok else "degraded",
        "app": settings.app_name,
        "version": settings.app_version,
        "database_connected": db_ok,
        "llm_provider": services.llm.active_provider_name(),
        "manuals_indexed": manual_count,
        "chunks_indexed": chunk_count,
        "graph_nodes": services.graph.graph.number_of_nodes(),
        "graph_edges": services.graph.graph.number_of_edges(),
    }
