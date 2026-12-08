"""Quantitative evaluation and ablation benchmark endpoints."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import BenchmarkRun
from app.schemas.evaluation import BenchmarkReportResponse, PipelineBenchmarkMetrics
from app.services.evaluator import run_ablation_benchmark


router = APIRouter(prefix="/evaluation", tags=["evaluation"])


def _to_report_response(record: BenchmarkRun) -> BenchmarkReportResponse:
    return BenchmarkReportResponse(
        run_id=record.id,
        run_name=record.run_name,
        dataset_version=record.dataset_version,
        created_at=record.created_at,
        pipelines=[PipelineBenchmarkMetrics.model_validate(item) for item in record.comparison_json],
        summary_highlights=record.metrics_json,
    )


@router.get("/latest", response_model=BenchmarkReportResponse)
def get_latest_benchmark(request: Request, db: Session = Depends(get_db)):
    latest = db.query(BenchmarkRun).order_by(BenchmarkRun.created_at.desc()).first()
    if not latest:
        services = request.app.state.services
        latest = run_ablation_benchmark(db, services.retriever, services.engine, save_artifacts=True)
    return _to_report_response(latest)


@router.post("/run", response_model=BenchmarkReportResponse)
def trigger_benchmark_run(request: Request, db: Session = Depends(get_db)):
    services = request.app.state.services
    record = run_ablation_benchmark(
        db,
        services.retriever,
        services.engine,
        run_name="FieldPulse Live Ablation Benchmark",
        save_artifacts=True,
    )
    return _to_report_response(record)
