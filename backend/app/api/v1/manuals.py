"""Technical manual knowledge-base management: list, upload, search chunks, and delete."""

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_optional
from app.db.database import get_db
from app.db.models import DocumentChunk, ManualDocument, User
from app.schemas.manuals import DocumentChunkResponse, ManualChunkListResponse, ManualDocumentResponse
from app.services.ingestion import ingest_manual_bytes


router = APIRouter(prefix="/manuals", tags=["manuals"])

ALLOWED_EXTENSIONS = (".pdf", ".md", ".txt")
MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB


@router.get("", response_model=list[ManualDocumentResponse])
def list_manuals(category: Optional[str] = Query(default=None), db: Session = Depends(get_db)):
    q = db.query(ManualDocument)
    if category and category not in ("All", ""):
        q = q.filter(ManualDocument.appliance_category == category)
    docs = q.order_by(ManualDocument.created_at.desc()).all()
    return [ManualDocumentResponse.model_validate(d) for d in docs]


@router.post("/upload", response_model=ManualDocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_manual(
    request: Request,
    file: UploadFile = File(...),
    title: str = Form(default=""),
    appliance_category: str = Form(default="Auto-Detect"),
    brand: str = Form(default="Generic"),
    model_pattern: str = Form(default="*"),
    source_license: str = Form(default="User Uploaded Service Manual"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    filename = file.filename or "manual.txt"
    if not filename.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Allowed formats: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    content_bytes = await file.read()
    if not content_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded manual file is empty.")
    if len(content_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Uploaded file exceeds 15 MB limit.",
        )

    services = request.app.state.services
    try:
        doc, created = ingest_manual_bytes(
            db,
            services.graph,
            title=title.strip() or filename,
            filename=filename,
            content_bytes=content_bytes,
            appliance_category=appliance_category,
            brand=brand.strip() or "Generic",
            model_pattern=model_pattern.strip() or "*",
            source_license=source_license.strip() or "User Uploaded",
            uploaded_by=current_user.id if current_user else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    if created:
        services.retriever.rebuild(db)

    return ManualDocumentResponse.model_validate(doc)


@router.get("/{document_id}/chunks", response_model=ManualChunkListResponse)
def get_manual_chunks(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(ManualDocument).filter(ManualDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Manual document not found.")
    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == doc.id)
        .order_by(DocumentChunk.chunk_index)
        .all()
    )
    return ManualChunkListResponse(
        document=ManualDocumentResponse.model_validate(doc),
        chunks=[DocumentChunkResponse.model_validate(c) for c in chunks],
    )


@router.get("/search/clauses")
def search_manual_clauses(
    request: Request,
    q: str = Query(..., min_length=2),
    mode: str = Query(default="fieldpulse_full"),
    category: Optional[str] = Query(default=None),
    top_k: int = Query(default=5, ge=1, le=20),
):
    services = request.app.state.services
    hits = services.retriever.search(
        query=q,
        mode=mode,
        top_k=top_k,
        appliance_category=category,
    )
    return {
        "query": q,
        "mode": mode,
        "results": [
            {
                "chunk_id": h.chunk.chunk_id,
                "document_id": h.chunk.document_id,
                "document_title": h.chunk.document_title,
                "appliance_category": h.chunk.appliance_category,
                "brand": h.chunk.brand,
                "page_number": h.chunk.page_number,
                "section_title": h.chunk.section_title,
                "content": h.chunk.content,
                "score": h.score,
                "channels": h.channels,
                "dense_score": h.dense_score,
                "bm25_score": h.bm25_score,
                "graph_score": h.graph_score,
            }
            for h in hits
        ],
    }


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_manual(document_id: str, request: Request, db: Session = Depends(get_db)):
    doc = db.query(ManualDocument).filter(ManualDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Manual document not found.")
    db.delete(doc)
    db.commit()
    request.app.state.services.retriever.rebuild(db)
