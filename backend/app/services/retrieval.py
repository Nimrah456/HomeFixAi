"""Hybrid retrieval engine combining Dense SVD embeddings, BM25 lexical search, Knowledge Graph traversal, RRF, and multi-signal reranking."""

from collections import Counter
from dataclasses import dataclass, field
import math
import re
from typing import Any, Optional

import numpy as np
from rank_bm25 import BM25Okapi
from sqlalchemy.orm import Session

from app.db.models import DocumentChunk, ManualDocument
from app.services.knowledge_graph import CausalKnowledgeGraph, FAULT_CATALOG


TOKEN_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def tokenize(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(text.lower())


def _extract_ngrams(tokens: list[str]) -> list[str]:
    if len(tokens) < 2:
        return list(tokens)
    bigrams = [f"{tokens[i]} {tokens[i + 1]}" for i in range(len(tokens) - 1)]
    return tokens + bigrams


def _l2_normalize_rows(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms = np.where(norms == 0.0, 1.0, norms)
    return matrix / norms


@dataclass
class IndexedChunk:
    chunk_id: str
    document_id: str
    document_title: str
    appliance_category: str
    brand: str
    page_number: int
    section_title: str
    content: str
    metadata: dict[str, Any]


@dataclass
class RetrievedCandidate:
    chunk: IndexedChunk
    score: float
    channels: list[str] = field(default_factory=list)
    dense_score: float = 0.0
    bm25_score: float = 0.0
    graph_score: float = 0.0


class QueryRewriter:
    """Expands colloquial user symptoms into canonical technical terms, components, and error-code aliases."""

    SYNONYM_MAP: dict[str, str] = {
        "won't drain": "not draining standing water drain pump impeller check valve coin trap",
        "not draining": "drain pump blockage impeller sump filter hose kink",
        "standing water": "drain pump clog check valve sump filter",
        "not cooling": "warm evaporator defrost heater condenser fan compressor sealed system refrigerant",
        "freezing up": "frost buildup evaporator defrost heater bi-metal thermostat air damper",
        "ice buildup": "defrost heater bi-metal thermostat evaporator coil",
        "won't start": "door interlock latch switch capacitor contactor thermal fuse power",
        "banging": "drum suspension damper shock absorber tub bearing unbalanced load",
        "vibrating": "suspension damper leveling feet tub bearing unbalanced",
        "shaking": "suspension shock absorber drum bearing unbalanced",
        "leaking": "gasket door seal base pan flood sensor drain tube inlet valve",
        "water on floor": "base pan flood sensor e15 door gasket drain tube",
        "not heating": "heating element thermistor magnetron hv diode bake igniter",
        "cold dishes": "heating element circulation heat pump ntc thermistor e09",
        "sparks": "arcing mica waveguide cover cavity magnetron",
        "gas smell": "gas leak valve shutoff igniter safety hazard",
        "warm air": "low refrigerant frozen evaporator coil capacitor condenser",
        "dripping indoors": "condensate drain pan float switch e5 p1",
        "dead": "thermal cutout fuse 240v breaker control board",
    }

    def rewrite(
        self,
        raw_query: str,
        appliance_category: Optional[str] = None,
        error_codes: Optional[list[str]] = None,
    ) -> str:
        lower = raw_query.lower()
        expansions: list[str] = [raw_query]
        for phrase, expanded in self.SYNONYM_MAP.items():
            if phrase in lower:
                expansions.append(expanded)

        if appliance_category and appliance_category not in ("Auto-Detect", "All", "Unknown"):
            expansions.append(appliance_category)

        if error_codes:
            for code in error_codes:
                expansions.append(code)
                for spec in FAULT_CATALOG:
                    if code.upper() in spec.error_codes:
                        expansions.append(f"{spec.subsystem} {spec.part_name} {' '.join(spec.keywords[:4])}")

        return " ".join(expansions)


class DenseSVDIndex:
    """Pure-NumPy sublinear TF-IDF + Truncated SVD dense vector index for zero-bloat semantic similarity."""

    def __init__(self, svd_dimensions: int = 128) -> None:
        self.svd_dimensions = svd_dimensions
        self.vocab: dict[str, int] = {}
        self.idf: Optional[np.ndarray] = None
        self.projection: Optional[np.ndarray] = None  # shape: (n_features, n_components)
        self.dense_matrix: Optional[np.ndarray] = None  # shape: (n_docs, n_components)

    def fit(self, corpus_texts: list[str]) -> None:
        n_docs = len(corpus_texts)
        doc_terms = [_extract_ngrams(tokenize(text)) for text in corpus_texts]
        df: Counter[str] = Counter()
        for terms in doc_terms:
            df.update(set(terms))

        # Keep most informative terms capped at 8,000 features
        top_terms = [term for term, _ in df.most_common(8000)]
        self.vocab = {term: idx for idx, term in enumerate(top_terms)}
        n_features = len(self.vocab)

        if n_docs == 0 or n_features == 0:
            self.idf = None
            self.projection = None
            self.dense_matrix = None
            return

        self.idf = np.array(
            [math.log((1.0 + n_docs) / (1.0 + df[term])) + 1.0 for term in top_terms],
            dtype=np.float32,
        )

        tfidf = np.zeros((n_docs, n_features), dtype=np.float32)
        for row_idx, terms in enumerate(doc_terms):
            tf_counts = Counter(t for t in terms if t in self.vocab)
            for term, count in tf_counts.items():
                col_idx = self.vocab[term]
                tfidf[row_idx, col_idx] = (1.0 + math.log(count)) * self.idf[col_idx]

        tfidf = _l2_normalize_rows(tfidf)
        k = min(self.svd_dimensions, n_docs, n_features)
        if n_docs >= 3 and n_features >= 3 and k >= 2:
            _, _, vt = np.linalg.svd(tfidf, full_matrices=False)
            self.projection = vt[:k].T  # (n_features, k)
            self.dense_matrix = _l2_normalize_rows(tfidf @ self.projection)
        else:
            self.projection = None
            self.dense_matrix = tfidf

    def search(self, query_text: str, top_n: int) -> list[tuple[int, float]]:
        if self.dense_matrix is None or self.idf is None or not self.vocab:
            return []

        terms = _extract_ngrams(tokenize(query_text))
        tf_counts = Counter(t for t in terms if t in self.vocab)
        if not tf_counts:
            return []

        q_vec = np.zeros((1, len(self.vocab)), dtype=np.float32)
        for term, count in tf_counts.items():
            col_idx = self.vocab[term]
            q_vec[0, col_idx] = (1.0 + math.log(count)) * self.idf[col_idx]

        q_vec = _l2_normalize_rows(q_vec)
        if self.projection is not None:
            q_dense = _l2_normalize_rows(q_vec @ self.projection)[0]
        else:
            q_dense = q_vec[0]

        sims = self.dense_matrix @ q_dense
        order = np.argsort(-sims)[:top_n]
        return [(int(idx), float(sims[idx])) for idx in order if sims[idx] > 0.0]


class HybridRetrievalEngine:
    """In-memory synchronized index over DocumentChunk records supporting ablation modes."""

    def __init__(self, graph: CausalKnowledgeGraph, svd_dimensions: int = 128, rrf_k: int = 60) -> None:
        self.graph = graph
        self.svd_dimensions = svd_dimensions
        self.rrf_k = rrf_k
        self.rewriter = QueryRewriter()

        self.chunks: list[IndexedChunk] = []
        self.chunk_map: dict[str, int] = {}
        self.bm25: Optional[BM25Okapi] = None
        self.dense_index = DenseSVDIndex(svd_dimensions=svd_dimensions)

    def rebuild(self, db: Session) -> int:
        """Reload all indexed document chunks from SQLite and rebuild dense, BM25, and graph links."""
        rows = (
            db.query(DocumentChunk, ManualDocument)
            .join(ManualDocument, DocumentChunk.document_id == ManualDocument.id)
            .filter(ManualDocument.status == "indexed")
            .order_by(ManualDocument.created_at, DocumentChunk.chunk_index)
            .all()
        )

        self.chunks = []
        self.chunk_map = {}
        corpus_texts: list[str] = []
        tokenized_corpus: list[list[str]] = []

        for idx, (chunk, doc) in enumerate(rows):
            indexed = IndexedChunk(
                chunk_id=chunk.id,
                document_id=doc.id,
                document_title=doc.title,
                appliance_category=doc.appliance_category,
                brand=doc.brand,
                page_number=chunk.page_number,
                section_title=chunk.section_title,
                content=chunk.content,
                metadata=chunk.metadata_json or {},
            )
            self.chunks.append(indexed)
            self.chunk_map[chunk.id] = idx

            enriched_text = f"{doc.appliance_category} {doc.brand} {chunk.section_title} {chunk.content}"
            corpus_texts.append(enriched_text)
            tokenized_corpus.append(tokenize(enriched_text))

            self.graph.link_manual_chunk(
                chunk_id=chunk.id,
                appliance_category=doc.appliance_category,
                content=chunk.content,
                section_title=chunk.section_title,
            )

        if not self.chunks:
            self.bm25 = None
            self.dense_index.fit([])
            return 0

        self.bm25 = BM25Okapi(tokenized_corpus)
        self.dense_index.fit(corpus_texts)
        return len(self.chunks)

    def _dense_rank(self, query_text: str, top_n: int) -> list[tuple[int, float]]:
        return self.dense_index.search(query_text, top_n)

    def _bm25_rank(self, query_text: str, top_n: int) -> list[tuple[int, float]]:
        if self.bm25 is None or not self.chunks:
            return []
        tokens = tokenize(query_text)
        if not tokens:
            return []
        scores = self.bm25.get_scores(tokens)
        order = np.argsort(-scores)[:top_n]
        return [(int(idx), float(scores[idx])) for idx in order if scores[idx] > 0.0]

    def _graph_rank(
        self,
        raw_query: str,
        appliance_category: Optional[str],
        error_codes: Optional[list[str]],
        top_n: int,
    ) -> list[tuple[int, float]]:
        fault_matches = self.graph.score_faults_for_query(
            query=raw_query,
            appliance_category=appliance_category,
            error_codes=error_codes,
        )
        chunk_scores: dict[int, float] = {}
        for item in fault_matches[:4]:
            fault_score = item["score"]
            for cid in item["linked_chunk_ids"]:
                idx = self.chunk_map.get(cid)
                if idx is not None:
                    chunk_scores[idx] = max(chunk_scores.get(idx, 0.0), fault_score)
        ranked = sorted(chunk_scores.items(), key=lambda pair: pair[1], reverse=True)
        return ranked[:top_n]

    def search(
        self,
        query: str,
        *,
        mode: str = "fieldpulse_full",
        top_k: int = 5,
        appliance_category: Optional[str] = None,
        brand: Optional[str] = None,
        error_codes: Optional[list[str]] = None,
    ) -> list[RetrievedCandidate]:
        """Execute retrieval according to the requested mode:
        - baseline_dense: Pure dense vector search on raw query
        - bm25_only: Pure BM25 lexical search on raw query
        - hybrid_rrf: Dense + BM25 fused via RRF on raw query
        - fieldpulse_full: Query rewrite + Dense + BM25 + Causal Knowledge Graph + Multi-Signal Reranker
        """
        if not self.chunks:
            return []

        pool_k = min(len(self.chunks), max(top_k * 4, 20))
        effective_query = (
            self.rewriter.rewrite(query, appliance_category=appliance_category, error_codes=error_codes)
            if mode == "fieldpulse_full"
            else query
        )

        dense_hits = (
            self._dense_rank(effective_query, pool_k)
            if mode in ("baseline_dense", "hybrid_rrf", "fieldpulse_full")
            else []
        )
        bm25_hits = (
            self._bm25_rank(effective_query, pool_k)
            if mode in ("bm25_only", "hybrid_rrf", "fieldpulse_full")
            else []
        )
        graph_hits = (
            self._graph_rank(query, appliance_category, error_codes, pool_k)
            if mode == "fieldpulse_full"
            else []
        )

        dense_score_map = dict(dense_hits)
        bm25_score_map = dict(bm25_hits)
        graph_score_map = dict(graph_hits)

        if mode == "baseline_dense":
            return [
                RetrievedCandidate(
                    chunk=self.chunks[idx],
                    score=round(score, 4),
                    channels=["dense_vector"],
                    dense_score=round(score, 4),
                )
                for idx, score in dense_hits[:top_k]
            ]

        if mode == "bm25_only":
            return [
                RetrievedCandidate(
                    chunk=self.chunks[idx],
                    score=round(score, 4),
                    channels=["bm25_lexical"],
                    bm25_score=round(score, 4),
                )
                for idx, score in bm25_hits[:top_k]
            ]

        fused_scores: dict[int, float] = {}
        channels_by_idx: dict[int, list[str]] = {}

        for channel_name, hits in (
            ("dense_vector", dense_hits),
            ("bm25_lexical", bm25_hits),
            ("knowledge_graph", graph_hits),
        ):
            for rank, (idx, _) in enumerate(hits, start=1):
                fused_scores[idx] = fused_scores.get(idx, 0.0) + 1.0 / (self.rrf_k + rank)
                channels_by_idx.setdefault(idx, []).append(channel_name)

        if mode == "hybrid_rrf":
            ordered = sorted(fused_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
            return [
                RetrievedCandidate(
                    chunk=self.chunks[idx],
                    score=round(score, 4),
                    channels=channels_by_idx[idx],
                    dense_score=round(dense_score_map.get(idx, 0.0), 4),
                    bm25_score=round(bm25_score_map.get(idx, 0.0), 4),
                )
                for idx, score in ordered
            ]

        max_bm25 = max(bm25_score_map.values(), default=1.0) or 1.0
        max_graph = max(graph_score_map.values(), default=1.0) or 1.0
        norm_codes = {c.upper().strip() for c in (error_codes or [])}

        reranked: list[RetrievedCandidate] = []
        for idx, rrf_score in fused_scores.items():
            chunk = self.chunks[idx]
            d_s = max(0.0, dense_score_map.get(idx, 0.0))
            b_s = bm25_score_map.get(idx, 0.0) / max_bm25
            g_s = graph_score_map.get(idx, 0.0) / max_graph

            bonus = 0.0
            if (
                appliance_category
                and appliance_category not in ("Auto-Detect", "All", "Unknown", "")
                and chunk.appliance_category.lower() == appliance_category.lower()
            ):
                bonus += 0.22
            if brand and brand not in ("Unknown", "Generic", "") and brand.lower() in chunk.brand.lower():
                bonus += 0.12
            chunk_codes = {c.upper() for c in chunk.metadata.get("error_codes", [])}
            if norm_codes and (norm_codes & chunk_codes):
                bonus += 0.30

            final_score = (rrf_score * 8.0) + (0.35 * d_s) + (0.35 * b_s) + (0.40 * g_s) + bonus
            reranked.append(
                RetrievedCandidate(
                    chunk=chunk,
                    score=round(final_score, 4),
                    channels=channels_by_idx[idx],
                    dense_score=round(d_s, 4),
                    bm25_score=round(b_s, 4),
                    graph_score=round(g_s, 4),
                )
            )

        reranked.sort(key=lambda c: c.score, reverse=True)
        return reranked[:top_k]
