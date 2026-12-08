"""FieldPulse AI FastAPI application entry point."""

from contextlib import asynccontextmanager
from dataclasses import dataclass
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.health import router as health_router
from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.core.security import SlidingWindowRateLimiter, get_client_ip
from app.db import database
from app.db.models import BenchmarkRun
from app.services.diagnostic_engine import DiagnosticEngine
from app.services.evaluator import run_ablation_benchmark
from app.services.knowledge_graph import CausalKnowledgeGraph
from app.services.llm_client import LLMService
from app.services.multimodal import MultimodalService
from app.services.retrieval import HybridRetrievalEngine
from app.services.seed_data import seed_database_and_index


logger = get_logger(__name__)


@dataclass
class ServiceContainer:
    graph: CausalKnowledgeGraph
    retriever: HybridRetrievalEngine
    llm: LLMService
    engine: DiagnosticEngine
    multimodal: MultimodalService
    rate_limiter: SlidingWindowRateLimiter


def build_services() -> ServiceContainer:
    settings = get_settings()
    graph = CausalKnowledgeGraph()
    retriever = HybridRetrievalEngine(
        graph=graph,
        svd_dimensions=settings.svd_dimensions,
        rrf_k=settings.rrf_k,
    )
    llm = LLMService()
    diag_engine = DiagnosticEngine(graph=graph, retriever=retriever, llm_service=llm)
    multimodal = MultimodalService()
    rate_limiter = SlidingWindowRateLimiter(max_requests=settings.rate_limit_per_minute, window_seconds=60)
    return ServiceContainer(
        graph=graph,
        retriever=retriever,
        llm=llm,
        engine=diag_engine,
        multimodal=multimodal,
        rate_limiter=rate_limiter,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    database.Base.metadata.create_all(bind=database.engine)
    services = build_services()
    app.state.services = services

    with database.SessionLocal() as db:
        seed_database_and_index(db, services.graph, services.retriever, services.engine)
        if db.query(BenchmarkRun).count() == 0:
            run_ablation_benchmark(db, services.retriever, services.engine, save_artifacts=True)

    logger.info("FieldPulse AI startup complete; indexed %d chunks.", len(services.retriever.chunks))
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=f"{settings.app_name} API",
        version=settings.app_version,
        description="Autonomous Field-Service Triage, Causal Knowledge-Graph Diagnostics & Dispatch Intelligence Platform.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_origin_regex=r"https://.*\.vercel\.app",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_context_and_rate_limit(request: Request, call_next):
        request_id = str(uuid.uuid4())[:8]
        start = time.perf_counter()
        if hasattr(app.state, "services") and request.url.path.startswith("/api/"):
            app.state.services.rate_limiter.check(get_client_ip(request))
        response = await call_next(request)
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time-Ms"] = str(latency_ms)
        return response

    app.include_router(health_router)
    app.include_router(api_v1_router)

    @app.get("/")
    def root():
        return {
            "app": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "health": "/health",
        }

    return app


app = create_app()
