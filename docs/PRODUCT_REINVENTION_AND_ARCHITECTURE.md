# Product Reinvention Strategy & System Architecture

## 1. Audit of Legacy Repository (`Nimrah456/HomeFixAi`)

An inspection of the original repository (`homefix/`) revealed:
- **Disconnected RAG & Server**: `ingest.py`, `query.py`, `graphquery.py`, and `agent.py` were standalone CLI prototypes using ChromaDB (`all-MiniLM-L6-v2`) and LangGraph `MemorySaver`, whereas `server.py` ignored ChromaDB entirely and performed ad-hoc DuckDuckGo web scraping (`DDGS`) + 3-second PDF downloads on `/api/chat`.
- **No Persistence or Auth**: `session_id` in `ChatRequest` was echoed back without storage; no SQL database, user accounts, or ticket history existed.
- **Keyword-Only Safety**: Hazard detection checked a static 9-word list without distinguishing routine water checks from lethal microwave HV capacitors, sealed R600a/R410A refrigerant lines, or combustible gas leaks.
- **Single-Page UI & Zero Verification**: `homefix-frontend/app/page.tsx` was a single chat page with hardcoded trending chips, zero tests, zero quantitative benchmarks, no Dockerfiles, and no CI/CD.

---

## 2. Evaluation of 5 Reinvention Directions

| Concept | Problem & Target Users | AI & Engineering Depth | Score (/10) |
|---|---|---|---|
| **A. FieldPulse AI — Autonomous Field-Service Triage, Causal Knowledge-Graph & Dispatch Intelligence** | Solves misdiagnosed truck rolls & missing parts for repair fleets, home-warranty providers & property ops | 6-stage agentic pipeline, NetworkX causal graph, 3-way Hybrid RAG (SVD Dense + BM25 + Graph) with RRF & multi-signal reranker, safety gatekeeper, parts/cost prediction, multimodal intake, ablation lab | **9.3 / 10 (Selected)** |
| **B. SpecGuard — Facility Equipment EHS Compliance & Inspection Copilot** | Cross-checks facility maintenance logs against NFPA/OSHA specs | Compliance rule graph + photo inspection audit | **8.2 / 10** |
| **C. ClaimVerify AI — Home Warranty Claims Adjudication Agent** | Automates breakdown vs. wear-and-tear warranty coverage decisions | Evidence extraction + policy graph + anomaly scoring | **8.1 / 10** |
| **D. AcousticTwin — Audio-First Predictive Anomaly Detection** | Detects rotating motor/bearing faults from audio spectrograms | Audio feature extraction + anomaly classifier (constrained by labeled audio data availability) | **7.8 / 10** |
| **E. PartsGraph — Right-to-Repair BOM & SKU Cross-Reference Agent** | Maps superseded OEM part numbers across PDF schematics | Automated BOM parser + SKU equivalence graph | **7.8 / 10** |

### Why **FieldPulse AI** Was Selected
1. **Builds directly on multimodal & manual assets** (`sample_manual.pdf`, Vision/Whisper intake, FastAPI, Next.js) while transforming the product into a genuine **decision-intelligence & dispatch platform**.
2. **Demonstrates non-trivial AI engineering**: pure vector RAG struggles on exact appliance error codes (`E24`, `4E`, `SY EF`) and multi-hop component-to-part causality, whereas FieldPulse's **Dense + BM25 + Causal Knowledge Graph + RRF + Multi-Signal Reranker** provides measurable, reproducible lifts.
3. **Safety-critical guardrails**: blocks dangerous DIY instructions on gas leaks, high-voltage microwave/HVAC capacitors, and pressurized refrigerant loops.

---

## 3. System Architecture

```text
Next.js 15 SaaS UI (Landing · Fleet Dashboard · Multimodal Triage · Tickets · Knowledge Base · Eval Lab · Auth)
        │  REST / JSON / Multipart / SSE
        ▼
FastAPI v1 API Layer (Auth JWT + Argon2id · Sliding-Window Rate Limiter · Request Telemetry)
        │
        ├──► Multimodal Service (Groq Vision qwen/qwen3.6-27b · Whisper v3 Turbo · Pillow Fallback)
        ├──► Manual Ingestion Pipeline (pdfplumber/pypdf · Section Chunking · Error-Code/SKU Extraction)
        └──► 6-Stage Diagnostic & Dispatch Engine
                ├── 1. Entity & Symptom Extractor
                ├── 2. Causal Knowledge Graph Traversal (NetworkX DiGraph)
                ├── 3. Safety & Hazard Gatekeeper (CRITICAL / MODERATE / LOW)
                ├── 4. 3-Way Hybrid Retrieval (SVD Dense + BM25Okapi + Graph) + RRF + Reranker
                ├── 5. Causal Fault Ranker, Parts SKU Predictor & P1-P4 Dispatch Router
                └── 6. Grounded Synthesis (Groq/OpenAI LLM or Deterministic Evidence Engine)
                        │
                        ▼
               SQLite + SQLAlchemy 2.0 + Alembic Migrations
```
