"""Standalone CLI runner for reproducible quantitative ablation benchmarks."""

import json
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.database import Base, SessionLocal, engine
from app.main import build_services
from app.services.evaluator import run_ablation_benchmark
from app.services.seed_data import seed_database_and_index


def main() -> None:
    Base.metadata.create_all(bind=engine)
    services = build_services()
    with SessionLocal() as db:
        seed_database_and_index(db, services.graph, services.retriever, services.engine)
        record = run_ablation_benchmark(
            db,
            services.retriever,
            services.engine,
            run_name="FieldPulse Reproducible Ablation Study",
            save_artifacts=True,
        )
        print(json.dumps({"summary": record.metrics_json, "pipelines": record.comparison_json}, indent=2))


if __name__ == "__main__":
    main()
