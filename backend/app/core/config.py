"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Centralized settings for FieldPulse AI backend."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "FieldPulse AI"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False

    # Database & Storage
    database_url: str = f"sqlite:///{(BACKEND_ROOT / 'fieldpulse.db').as_posix()}"
    manuals_dir: str = str(BACKEND_ROOT / "data" / "manuals")
    eval_results_dir: str = str(BACKEND_ROOT / "evaluation" / "results")

    # Security & Auth
    jwt_secret_key: str = "fieldpulse-dev-secret-change-in-production-32bytes"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 720
    rate_limit_per_minute: int = 120

    # CORS
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # LLM / Multimodal Providers (optional; engine runs deterministically without keys)
    groq_api_key: str | None = None
    openai_api_key: str | None = None
    llm_model: str = "openai/gpt-oss-120b"
    vision_model: str = "qwen/qwen3.6-27b"
    whisper_model: str = "whisper-large-v3-turbo"
    llm_timeout_seconds: float = 20.0

    # Retrieval Hyperparameters
    rrf_k: int = 60
    default_top_k: int = 5
    svd_dimensions: int = 128

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
