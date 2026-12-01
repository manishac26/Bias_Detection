from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.core.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


def _settings(tmp_path: Path, **overrides) -> Settings:
    values = {
        "database_url": f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        "upload_dir": str(tmp_path / "uploads"),
        "auto_train_demo": False,
        "allow_training": True,
        "llm_provider": "none",
    }
    values.update(overrides)
    return Settings(**values)


@pytest.fixture(scope="session")
def client(tmp_path_factory) -> TestClient:
    tmp = tmp_path_factory.mktemp("biaslens-api")
    settings = _settings(
        tmp,
        model_path=str(PROJECT_ROOT / "models" / "biaslens_baseline.joblib"),
        model_metadata_path=str(PROJECT_ROOT / "models" / "model_metadata.json"),
        evaluation_path=str(PROJECT_ROOT / "models" / "evaluation.json"),
        development_dataset_path=str(
            PROJECT_ROOT / "data" / "development" / "biaslens_dev.jsonl"
        ),
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def training_client(tmp_path_factory) -> TestClient:
    tmp = tmp_path_factory.mktemp("biaslens-training")
    settings = _settings(
        tmp,
        model_path=str(tmp / "trained.joblib"),
        model_metadata_path=str(tmp / "trained_metadata.json"),
        evaluation_path=str(tmp / "evaluation.json"),
        development_dataset_path=str(
            PROJECT_ROOT / "data" / "development" / "biaslens_dev.jsonl"
        ),
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def disabled_training_client(tmp_path_factory) -> TestClient:
    tmp = tmp_path_factory.mktemp("biaslens-disabled")
    settings = _settings(
        tmp,
        allow_training=False,
        model_path=str(PROJECT_ROOT / "models" / "biaslens_baseline.joblib"),
        model_metadata_path=str(PROJECT_ROOT / "models" / "model_metadata.json"),
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client
