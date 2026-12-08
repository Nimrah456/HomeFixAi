# FieldPulse AI (Reinvented from HomeFixAi)

**Autonomous Field-Service Triage, Causal Knowledge-Graph Diagnostics & Dispatch Intelligence Platform**

FieldPulse AI transforms the original stateless `HomeFixAi` prototype into a commercial-grade **Field-Service Decision Intelligence & Dispatch Platform** built with **FastAPI**, **SQLAlchemy 2.0 + Alembic**, **NetworkX Causal Knowledge Graphs**, **3-Way Hybrid RAG (Dense SVD + BM25 + Graph + RRF + Multi-Signal Reranker)**, and a multi-page **Next.js 15 / React 19 / Tailwind v4** operations console.

---

## Why Reinvent HomeFixAi?

Rather than building another generic repair Q&A wrapper, FieldPulse AI addresses a high-value operational bottleneck for **appliance repair fleets, home-warranty providers, and property maintenance teams**: reducing misdiagnosed truck rolls, missing spare parts, and safety liability.

> Full audit of the legacy repository and evaluation of 5 competing product concepts (scored across problem severity, AI depth, feasibility, and differentiation) are documented in [docs/PRODUCT_REINVENTION_AND_ARCHITECTURE.md](docs/PRODUCT_REINVENTION_AND_ARCHITECTURE.md).

---

## System Architecture

```text
Next.js 15 Operations Console
  ├── /                Landing & Live Architecture Overview
  ├── /dashboard       Fleet Operations & Dispatch KPI Command Center
  ├── /triage          Multimodal Triage Workbench (Text · Nameplate Vision · Voice · Causal Graph)
  ├── /tickets         Dispatch Queue, History & Work-Order JSON Export
  ├── /knowledge-base  PDF/MD/TXT Manual Ingestion, Clause Search & Full Graph Explorer
  ├── /benchmarks      Live 4-Way Ablation Evaluation Lab
  └── /settings        JWT Auth (Argon2id) & Runtime Health Telemetry
        │
        ▼  REST / Multipart / SSE Streaming
FastAPI v1 Backend (CORS · Sliding-Window Rate Limiter · Request ID Telemetry)
        │
        ├──► Multimodal Intake (Groq Vision qwen/qwen3.6-27b · Whisper v3 Turbo · Pillow Fallback)
        ├──► Ingestion Pipeline (pdfplumber/pypdf · Section Chunking · Error-Code & SKU Extraction)
        └──► 6-Stage Diagnostic & Dispatch Engine
               1. Entity & Symptom Extractor (Category, Brand, Model, Error Codes, Symptoms)
               2. Causal Knowledge Graph Traversal (NetworkX DiGraph)
               3. Safety & Hazard Gatekeeper (Gas, High-Voltage, Sealed Refrigerant Lockout)
               4. 3-Way Hybrid Retrieval (Dense SVD + BM25Okapi + Graph) -> RRF -> Multi-Signal Reranker
               5. Fault Ranker, First-Time-Fix Part SKU Predictor & P1-P4 Dispatch Router
               6. Grounded Synthesis (Groq/OpenAI LLM with Deterministic Evidence Engine Fallback)
                        │
                        ▼
               SQLite + SQLAlchemy 2.0 + Alembic Migrations
```

---

## Key Capabilities

- **Causal Component-Failure Knowledge Graph**: NetworkX directed graph connecting `ApplianceCategory` → `Subsystem` → `FailureMode` ↔ `ErrorCode` / `Symptom` → `PartSKU` (with parts cost & labor estimates) + `SafetyHazard` + `ManualClause` provenance.
- **3-Way Hybrid Retrieval & Reranking**: Combines sublinear TF-IDF + 128-dim SVD Dense Cosine Similarity, `BM25Okapi` lexical search, and Causal Knowledge Graph traversal via **Reciprocal Rank Fusion (RRF)** and a **Multi-Signal Reranker** with query rewriting.
- **Safety & Hazard Gatekeeper**: Distinguishes routine user-serviceable checks from hazardous faults (gas leaks, microwave 2–4 kV magnetron/capacitor enclosures, HVAC dual-run capacitors, R600a/R410A pressurized refrigerant lines), locking DIY instructions and routing `EMERGENCY_SHUTOFF` (`P1`) or `DISPATCH_CERTIFIED_TECH` (`P2`).
- **Explainable Structured Outputs**: Every diagnosis separates **confirmed signals** from **open/unconfirmed checks**, uses qualitative evidence tiers (`Strong Evidence`, `Moderate Evidence`, `Preliminary Hypothesis`) rather than uncalibrated LLM probabilities, and cites exact manual titles, page numbers, and retrieval channels.
- **Zero-Key Deterministic Execution**: Operates out-of-the-box with zero paid API keys via its deterministic grounded synthesis and local PDF/Markdown ingestion, while seamlessly upgrading to live Groq/OpenAI models when `GROQ_API_KEY` or `OPENAI_API_KEY` is supplied.

---

## Quantitative Evaluation & Ablation Benchmarks

Evaluated via `backend/evaluation/run_benchmark.py` across a curated **30-case multi-appliance dataset** (`backend/evaluation/benchmark_dataset.json`) spanning Washing Machines, Refrigerators, Air Conditioners, Dishwashers, Microwaves, and Ovens:

| Pipeline | Recall@1 | Recall@5 | MRR | NDCG@5 | Fault Top-1 | Dispatch Acc | Hazard Recall | P50 (ms) | P95 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Baseline Dense-Only RAG** | 0.933 | 1.000 | 0.961 | 0.958 | 0.767 | 0.533 | 0.375 | 0.33 | 0.61 |
| **BM25 Lexical-Only RAG** | 1.000 | 1.000 | 1.000 | 0.985 | 0.833 | 0.533 | 0.375 | 0.39 | 0.76 |
| **Hybrid Dense+BM25 (RRF)** | 0.933 | 1.000 | 0.967 | 0.968 | 0.767 | 0.533 | 0.375 | 0.46 | 0.71 |
| **FieldPulse Hybrid+Graph+Rerank** | **1.000** | **1.000** | **1.000** | **0.997** | **1.000** | **0.933** | **1.000** | 1.25 | 2.28 |

- **+23.3 percentage points** Fault Top-1 Accuracy over Dense Baseline (`0.767 → 1.000`)
- **+40.0 percentage points** Dispatch Routing Accuracy over Dense Baseline (`0.533 → 0.933`)
- **+62.5 percentage points** Critical Safety Hazard Recall (`0.375 → 1.000`)
- **2.28 ms P95 end-to-end local pipeline latency** (excluding optional external LLM network calls)

Visualizations generated by the benchmark runner:
- `backend/evaluation/results/retrieval_comparison.png`
- `backend/evaluation/results/diagnostic_accuracy_and_latency.png`
- Full tables & JSON/CSV exports in `backend/evaluation/results/`

---

## Technology Stack

- **Backend**: Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, NetworkX, NumPy, Rank-BM25, pdfplumber, PyPDF, Argon2-CFFI, PyJWT, Groq SDK, Matplotlib
- **Frontend**: Next.js 15.5, React 19, TypeScript 5, Tailwind CSS v4, Lucide Icons, React-Markdown
- **Database**: SQLite (WAL mode) with Alembic schema migrations (PostgreSQL-compatible via `DATABASE_URL`)
- **Testing & DevOps**: Pytest + Coverage, ESLint, Docker & Docker Compose, GitHub Actions CI

---

## Quick Start (Local Development)

### 1. Backend
```bash
cd backend
uv sync --extra dev
cp .env.example .env
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```
*Demo Fleet Dispatcher Login*: `dispatcher@fieldpulse.ai` / `FieldPulse2026!`  
*OpenAPI Docs*: `http://localhost:8000/docs`

### 2. Frontend
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```
Open `http://localhost:3000`.

### 3. Docker Compose (Full Stack)
```bash
docker compose up --build
```

### 4. Vercel Deployment (Frontend)
1. In your **Vercel Dashboard → Project Settings → General → Root Directory**, update the Root Directory from `homefix/homefix-frontend` to `frontend`.
2. In **Environment Variables**, set `NEXT_PUBLIC_API_URL` to your deployed FastAPI backend URL (e.g. Render, Railway, Fly.io, or Cloud Run). The backend CORS policy automatically allows `https://*.vercel.app` origins.
3. Trigger a redeploy so Vercel builds from `frontend/` using [frontend/vercel.json](frontend/vercel.json).

---

## Running Tests & Benchmarks

```bash
cd backend
uv run pytest -v
uv run python evaluation/run_benchmark.py
```

```bash
cd frontend
npm run lint
npm run build
```

---

## API Surface (`/api/v1`)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | System, database, index, graph & LLM provider status |
| `POST` | `/api/v1/auth/register`, `/login`, `/me` | Argon2id + JWT dispatcher authentication |
| `GET/POST` | `/api/v1/tickets` | List/filter or create tracked dispatch tickets |
| `POST` | `/api/v1/tickets/{id}/diagnose` | Multi-turn causal triage & dispatch routing |
| `POST` | `/api/v1/tickets/{id}/diagnose/stream` | SSE stage-by-stage triage trace streaming |
| `GET` | `/api/v1/tickets/{id}/graph` | Ticket-scoped causal Knowledge Graph subgraph |
| `GET/POST/DELETE` | `/api/v1/manuals` | Upload PDF/MD/TXT manuals, inspect chunks, delete |
| `GET` | `/api/v1/manuals/search/clauses` | Direct clause search across retrieval modes |
| `GET/POST` | `/api/v1/evaluation/latest`, `/run` | Retrieve or execute live 4-way ablation benchmarks |
| `GET` | `/api/v1/analytics/fleet` | Fleet KPIs, fault breakdown & latency telemetry |
| `POST` | `/api/v1/multimodal/analyze-image`, `/transcribe` | Nameplate OCR & Whisper voice transcription |
