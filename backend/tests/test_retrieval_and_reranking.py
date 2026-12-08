"""Unit tests for HybridRetrievalEngine (Dense SVD, BM25, RRF, QueryRewriter, and Reranker)."""

from app.services.knowledge_graph import CausalKnowledgeGraph
from app.services.retrieval import HybridRetrievalEngine, IndexedChunk, QueryRewriter


def test_query_rewriter_expands_colloquial_terms():
    rewriter = QueryRewriter()
    expanded = rewriter.rewrite(
        "My washer won't drain and shows 4E",
        appliance_category="Washing Machine",
        error_codes=["4E"],
    )
    assert "drain pump" in expanded.lower()
    assert "washing machine" in expanded.lower()
    assert "4e" in expanded.lower()


def test_retrieval_modes_return_ranked_candidates():
    kg = CausalKnowledgeGraph()
    engine = HybridRetrievalEngine(graph=kg)
    engine.chunks = [
        IndexedChunk(
            chunk_id="c1",
            document_id="d1",
            document_title="Dishwasher Manual",
            appliance_category="Dishwasher",
            brand="Bosch",
            page_number=4,
            section_title="Drainage E24",
            content="Dishwasher error E24 indicates blocked sump filter or drain pump SKU-DW-DP112.",
            metadata={"error_codes": ["E24"]},
        ),
        IndexedChunk(
            chunk_id="c2",
            document_id="d2",
            document_title="Refrigerator Manual",
            appliance_category="Refrigerator",
            brand="LG",
            page_number=9,
            section_title="Defrost Heater",
            content="Error SY EF indicates evaporator defrost heater failure or ice buildup.",
            metadata={"error_codes": ["SY EF"]},
        ),
        IndexedChunk(
            chunk_id="c3",
            document_id="d3",
            document_title="Oven Manual",
            appliance_category="Oven",
            brand="GE",
            page_number=12,
            section_title="Gas Igniter",
            content="Strong gas odor requires immediate gas valve shutoff and certified technician.",
            metadata={"error_codes": ["F2"]},
        ),
    ]
    engine.chunk_map = {"c1": 0, "c2": 1, "c3": 2}
    texts = [f"{c.appliance_category} {c.brand} {c.section_title} {c.content}" for c in engine.chunks]
    from rank_bm25 import BM25Okapi
    from app.services.retrieval import tokenize

    engine.bm25 = BM25Okapi([tokenize(t) for t in texts])
    engine.dense_index.fit(texts)

    for mode in ("baseline_dense", "bm25_only", "hybrid_rrf", "fieldpulse_full"):
        hits = engine.search(
            "Bosch dishwasher standing water E24",
            mode=mode,
            top_k=2,
            appliance_category="Dishwasher",
            brand="Bosch",
            error_codes=["E24"],
        )
        assert hits
        assert hits[0].chunk.chunk_id == "c1"
