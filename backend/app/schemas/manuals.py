"""Pydantic schemas for manual documents and chunks."""

from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel


class DocumentChunkResponse(BaseModel):
    id: str
    document_id: str
    chunk_index: int
    page_number: int
    section_title: str
    content: str
    metadata_json: dict[str, Any]

    model_config = {"from_attributes": True}


class ManualDocumentResponse(BaseModel):
    id: str
    title: str
    appliance_category: str
    brand: str
    model_pattern: str
    filename: str
    source_license: str
    page_count: int
    chunk_count: int
    status: str
    error_message: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ManualChunkListResponse(BaseModel):
    document: ManualDocumentResponse
    chunks: list[DocumentChunkResponse]
