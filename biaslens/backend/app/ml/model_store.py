"""Model persistence and metadata loading."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import joblib

from app.ml.classifier import TrainedModel


def save_model(
    model: TrainedModel,
    model_path: str | Path,
    metadata_path: str | Path,
) -> None:
    model_path = Path(model_path)
    metadata_path = Path(metadata_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path)
    digest = hashlib.sha256()
    with model_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    metadata = dict(model.metadata)
    metadata["artifact_sha256"] = digest.hexdigest()
    metadata_path.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )


def load_model(model_path: str | Path) -> TrainedModel | None:
    path = Path(model_path)
    if not path.exists():
        return None
    return joblib.load(path)


def load_metadata(metadata_path: str | Path) -> dict[str, Any] | None:
    path = Path(metadata_path)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
