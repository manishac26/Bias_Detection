"""Model lifecycle: load, reload, status, prediction."""

from __future__ import annotations

import logging
from pathlib import Path

from app.core.config import Settings
from app.ml.classifier import TrainedModel, predict_scores
from app.ml.model_store import load_metadata, load_model

logger = logging.getLogger(__name__)


class ModelUnavailableError(RuntimeError):
    """Raised when prediction is requested without a usable model."""


class ModelService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.bundle: TrainedModel | None = None
        self.metadata: dict | None = None
        self.message = "Model has not been loaded."
        self.reload()

    @property
    def available(self) -> bool:
        return self.bundle is not None

    def reload(self) -> None:
        self.bundle = load_model(self.settings.model_path)
        self.metadata = load_metadata(self.settings.model_metadata_path)
        if self.bundle is None:
            self.message = (
                "No trained model file was found. Train the baseline or enable "
                "automatic demonstration training."
            )
            logger.warning("Model unavailable at %s", self.settings.model_path)
            return
        if self.metadata is None:
            self.metadata = self.bundle.metadata
        self.message = "Model loaded."
        logger.info(
            "Loaded model %s (%s labels, demo=%s)",
            self.metadata.get("version", "unknown"),
            len(self.bundle.labels),
            self.metadata.get("demonstration_mode"),
        )

    def predict(self, text: str) -> dict[str, dict[str, float]]:
        if self.bundle is None:
            raise ModelUnavailableError(self.message)
        return predict_scores(self.bundle, text)

    def evaluation_available(self) -> bool:
        return Path(self.settings.evaluation_path).exists()

    def status(self) -> dict:
        metadata = self.metadata or {}
        labels = metadata.get("labels") or (self.bundle.labels if self.bundle else [])
        thresholds = metadata.get("thresholds") or {}
        threshold = (
            min(thresholds.values())
            if thresholds
            else self.settings.decision_threshold
        )
        return {
            "available": self.available,
            "model_type": (
                "TF-IDF (word 1-2 grams) + one-vs-rest logistic regression"
                if self.available
                else "unavailable"
            ),
            "version": str(metadata.get("version", "unavailable")),
            "demonstration_mode": bool(metadata.get("demonstration_mode", True)),
            "trained_at": metadata.get("trained_at"),
            "labels": labels,
            "calibration": metadata.get("calibration"),
            "datasets": metadata.get("datasets", []),
            "n_train": metadata.get("n_train"),
            "threshold": float(threshold),
            "evaluation_available": self.evaluation_available(),
            "message": self.message,
        }
