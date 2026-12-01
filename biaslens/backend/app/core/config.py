"""Application configuration.

All runtime configuration is supplied through environment variables (optionally
loaded from a project-root ``.env`` file).  See ``.env.example``.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = Path(__file__).resolve().parents[2]
KNOWLEDGE_DIR = Path(__file__).resolve().parents[1] / "knowledge"


class Settings(BaseSettings):
    """Runtime settings for BiasLens."""

    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(BACKEND_ROOT / ".env")),
        env_prefix="BIASLENS_",
        extra="ignore",
        case_sensitive=False,
        protected_namespaces=("settings_",),
    )

    app_name: str = "BiasLens"
    app_version: str = "0.1.0"
    environment: str = "development"
    api_prefix: str = "/api"
    log_level: str = "INFO"

    # Storage
    database_url: str = f"sqlite:///{(BACKEND_ROOT / 'biaslens.db').as_posix()}"
    model_path: str = str(PROJECT_ROOT / "models" / "biaslens_baseline.joblib")
    model_metadata_path: str = str(PROJECT_ROOT / "models" / "model_metadata.json")
    evaluation_path: str = str(PROJECT_ROOT / "models" / "evaluation.json")
    development_dataset_path: str = str(
        PROJECT_ROOT / "data" / "development" / "biaslens_dev.jsonl"
    )
    upload_dir: str = str(PROJECT_ROOT / "data" / "processed" / "uploads")

    # Behaviour
    auto_train_demo: bool = True
    allow_training: bool = True
    random_seed: int = 42
    decision_threshold: float = 0.5
    min_reasoning_chars: int = 40
    min_reasoning_words: int = 8

    # Input limits
    max_scenario_chars: int = 5000
    max_reasoning_chars: int = 12000
    max_optional_chars: int = 4000
    max_dataset_mb: int = 5

    # HTTP
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Optional explanation provider. The application works without these.
    llm_provider: str = "none"
    llm_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "BIASLENS_LLM_API_KEY", "LLM_API_KEY", "OPENAI_API_KEY"
        ),
    )
    llm_model: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_timeout_seconds: float = 20.0

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_dataset_bytes(self) -> int:
        return int(self.max_dataset_mb * 1024 * 1024)

    @property
    def is_llm_configured(self) -> bool:
        return (
            self.llm_provider.strip().lower() not in {"", "none", "disabled"}
            and bool(self.llm_api_key)
            and bool(self.llm_model)
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
