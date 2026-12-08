"""Unit tests for manual text extraction, chunking, metadata parsing, and Causal Knowledge Graph."""

from app.services.ingestion import chunk_pages, clean_manual_text, detect_appliance_category, extract_chunk_metadata
from app.services.knowledge_graph import CausalKnowledgeGraph


def test_clean_and_chunk_pages():
    raw = "Page 1 of 10\n# Drain Pump Service\n" + ("Check error code E24 and inspect sump filter. " * 40)
    cleaned = clean_manual_text(raw)
    assert "Page 1 of 10" not in cleaned

    chunks = chunk_pages([{"page_number": 2, "text": cleaned}], chunk_size=300, overlap=60)
    assert len(chunks) >= 3
    assert all(c["page_number"] == 2 for c in chunks)
    assert chunks[0]["section_title"] == "Drain Pump Service"


def test_metadata_and_category_detection():
    text = "Bosch dishwasher E24 standing water in sump. Replace SKU-DW-DP112. Warning: disconnect power."
    cat = detect_appliance_category(text)
    assert cat == "Dishwasher"

    meta = extract_chunk_metadata(text, cat, "Bosch")
    assert "E24" in meta["error_codes"]
    assert "SKU-DW-DP112" in meta["part_numbers"]
    assert meta["contains_safety_guidance"] is True


def test_knowledge_graph_fault_scoring_and_subgraph():
    kg = CausalKnowledgeGraph()
    assert kg.graph.number_of_nodes() > 40
    assert kg.graph.number_of_edges() > 60

    matches = kg.score_faults_for_query(
        query="Samsung washer showing 4E and standing water not draining",
        appliance_category="Washing Machine",
        error_codes=["4E"],
    )
    assert matches
    assert matches[0]["spec"].fault_id == "wm_drain_pump_clog"
    assert matches[0]["spec"].part_sku == "SKU-WM-DP210"

    sub = kg.export_subgraph(fault_ids=["wm_drain_pump_clog"])
    assert any(n["id"] == "fault:wm_drain_pump_clog" for n in sub["nodes"])
    assert any(n["id"] == "part:SKU-WM-DP210" for n in sub["nodes"])
