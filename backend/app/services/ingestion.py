"""Technical manual ingestion: PDF/MD/TXT extraction, cleaning, section chunking, and metadata enrichment."""

import hashlib
import io
import re
from typing import Any

import pdfplumber
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.db.models import DocumentChunk, ManualDocument
from app.services.knowledge_graph import CausalKnowledgeGraph


ERROR_CODE_PATTERN = re.compile(
    r"\b(?:[EFH]\d{1,3}|[A-Z]{1,2}\d{1,2}|4E|5E|OE|IE|UE|UB|DC|DE1|DE2|SY\s?EF|ER\s?[A-Z]{2}|CH\d{2}|LC|AE|HE|ND)\b"
)
PART_SKU_PATTERN = re.compile(r"\b(?:SKU-[A-Z]{2}-[A-Z0-9]+|[A-Z]{2,3}\d{2}-\d{5}[A-Z]?|WPW?\d{7,9})\b")

APPLIANCE_KEYWORDS = {
    "Washing Machine": ("washing machine", "washer", "spin cycle", "drum", "detergent drawer", "coin trap"),
    "Refrigerator": ("refrigerator", "freezer", "evaporator", "condenser", "crisper", "defrost", "r600a"),
    "Air Conditioner": ("air conditioner", "hvac", "split ac", "r410a", "condensate", "thermostat", "outdoor unit"),
    "Dishwasher": ("dishwasher", "spray arm", "sump", "rinse aid", "cutlery", "e15", "e24"),
    "Microwave": ("microwave", "magnetron", "waveguide", "turntable", "cavity", "hv diode"),
    "Oven": ("oven", "range", "bake element", "broil", "igniter", "self-clean", "rtd probe"),
}


def clean_manual_text(text: str) -> str:
    """Normalize whitespace and remove noisy page-furniture artifacts."""
    lines = [line.strip() for line in text.replace("\r\n", "\n").split("\n")]
    cleaned_lines = [line for line in lines if line and not re.match(r"^page\s+\d+\s*(of\s+\d+)?$", line, re.I)]
    joined = "\n".join(cleaned_lines)
    return re.sub(r"\n{3,}", "\n\n", joined).strip()


def detect_appliance_category(text: str, fallback: str = "General") -> str:
    lower = text.lower()
    best_cat = fallback
    best_hits = 0
    for category, kws in APPLIANCE_KEYWORDS.items():
        hits = sum(1 for kw in kws if kw in lower)
        if hits > best_hits:
            best_hits = hits
            best_cat = category
    return best_cat


def extract_chunk_metadata(text: str, appliance_category: str, brand: str) -> dict[str, Any]:
    codes = sorted(set(ERROR_CODE_PATTERN.findall(text.upper())))
    parts = sorted(set(PART_SKU_PATTERN.findall(text.upper())))
    has_hazard = any(
        term in text.lower()
        for term in ("warning", "caution", "danger", "high voltage", "gas", "refrigerant", "disconnect power")
    )
    return {
        "appliance_category": appliance_category,
        "brand": brand,
        "error_codes": codes[:12],
        "part_numbers": parts[:8],
        "contains_safety_guidance": has_hazard,
    }


def extract_pages_from_bytes(filename: str, content_bytes: bytes) -> list[dict[str, Any]]:
    """Extract cleaned page-level text from PDF, Markdown, or plain text bytes."""
    lower_name = filename.lower()
    if lower_name.endswith(".pdf"):
        pages: list[dict[str, Any]] = []
        try:
            with pdfplumber.open(io.BytesIO(content_bytes)) as pdf:
                for idx, page in enumerate(pdf.pages, start=1):
                    txt = clean_manual_text(page.extract_text() or "")
                    if txt:
                        pages.append({"page_number": idx, "text": txt})
        except Exception:
            pages = []

        if not pages:
            reader = PdfReader(io.BytesIO(content_bytes))
            for idx, page in enumerate(reader.pages, start=1):
                txt = clean_manual_text(page.extract_text() or "")
                if txt:
                    pages.append({"page_number": idx, "text": txt})
        return pages

    decoded = content_bytes.decode("utf-8", errors="replace")
    sections = re.split(r"\n(?=##?\s+)", decoded)
    pages = []
    for idx, sec in enumerate(sections, start=1):
        txt = clean_manual_text(sec)
        if txt:
            pages.append({"page_number": idx, "text": txt})
    return pages or [{"page_number": 1, "text": clean_manual_text(decoded)}]


def chunk_pages(
    pages: list[dict[str, Any]],
    chunk_size: int = 850,
    overlap: int = 160,
) -> list[dict[str, Any]]:
    """Section-aware sliding-window chunking preserving page numbers and headings."""
    chunks: list[dict[str, Any]] = []
    for page in pages:
        page_num = page["page_number"]
        text = page["text"]
        first_line = text.split("\n", 1)[0].lstrip("# ").strip()
        section_title = first_line[:120] if len(first_line) <= 120 else "Technical Specification"

        if len(text) <= chunk_size:
            chunks.append(
                {
                    "page_number": page_num,
                    "section_title": section_title,
                    "content": text,
                }
            )
            continue

        start = 0
        while start < len(text):
            end = min(len(text), start + chunk_size)
            if end < len(text):
                split_at = text.rfind("\n", start + int(chunk_size * 0.55), end)
                if split_at == -1:
                    split_at = text.rfind(" ", start + int(chunk_size * 0.55), end)
                if split_at > start:
                    end = split_at

            segment = text[start:end].strip()
            if segment:
                chunks.append(
                    {
                        "page_number": page_num,
                        "section_title": section_title,
                        "content": segment,
                    }
                )
            if end >= len(text):
                break
            start = max(end - overlap, start + 1)

    return chunks


def ingest_manual_bytes(
    db: Session,
    graph: CausalKnowledgeGraph,
    *,
    title: str,
    filename: str,
    content_bytes: bytes,
    appliance_category: str = "Auto-Detect",
    brand: str = "Generic",
    model_pattern: str = "*",
    source_license: str = "Technical Service Bulletin",
    uploaded_by: str | None = None,
) -> tuple[ManualDocument, bool]:
    """Ingest a technical manual into SQLite and link extracted clauses into the Causal Knowledge Graph.

    Returns (document, created_new).
    """
    file_hash = hashlib.sha256(content_bytes).hexdigest()
    existing = db.query(ManualDocument).filter(ManualDocument.file_hash == file_hash).first()
    if existing:
        return existing, False

    pages = extract_pages_from_bytes(filename, content_bytes)
    if not pages:
        raise ValueError("No readable text could be extracted from the uploaded manual.")

    combined_preview = "\n".join(p["text"] for p in pages[:3])
    resolved_category = (
        detect_appliance_category(combined_preview)
        if appliance_category in ("Auto-Detect", "", "Unknown")
        else appliance_category
    )

    doc = ManualDocument(
        title=title,
        appliance_category=resolved_category,
        brand=brand,
        model_pattern=model_pattern,
        filename=filename,
        file_hash=file_hash,
        source_license=source_license,
        page_count=len(pages),
        chunk_count=0,
        status="processing",
        uploaded_by=uploaded_by,
    )
    db.add(doc)
    db.flush()

    raw_chunks = chunk_pages(pages)
    for idx, item in enumerate(raw_chunks):
        meta = extract_chunk_metadata(item["content"], resolved_category, brand)
        chunk = DocumentChunk(
            document_id=doc.id,
            chunk_index=idx,
            page_number=item["page_number"],
            section_title=item["section_title"],
            content=item["content"],
            metadata_json=meta,
        )
        db.add(chunk)
        db.flush()
        graph.link_manual_chunk(
            chunk_id=chunk.id,
            appliance_category=resolved_category,
            content=item["content"],
            section_title=item["section_title"],
        )

    doc.chunk_count = len(raw_chunks)
    doc.status = "indexed"
    db.commit()
    db.refresh(doc)
    return doc, True
