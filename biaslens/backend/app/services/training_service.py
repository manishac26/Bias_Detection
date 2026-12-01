"""Safe training orchestration for the development dataset and validated uploads."""

from __future__ import annotations

import logging
import threading
from pathlib import Path

from app.core.config import Settings
from app.ml.classifier import ModelTrainingError, TrainedModel, train_baseline
from app.ml.dataset import (
    DatasetValidationError,
    assert_no_split_leakage,
    validate_records,
)
from app.ml.model_store import save_model
from app.services.dataset_service import DatasetService

logger = logging.getLogger(__name__)


class TrainingDisabledError(RuntimeError):
    pass


class TrainingInProgressError(RuntimeError):
    pass


class TrainingService:
    def __init__(self, settings: Settings, datasets: DatasetService) -> None:
        self.settings = settings
        self.datasets = datasets
        self._lock = threading.Lock()

    def _train_for_records(
        self, records: list[dict], dataset_names: list[str]
    ) -> TrainedModel:
        summary = validate_records(records)
        if not summary["valid"]:
            first = summary["errors"][0]["message"] if summary["errors"] else "Invalid data."
            raise DatasetValidationError(first)
        assert_no_split_leakage(records, train_split="train", eval_split="test")
        assert_no_split_leakage(records, train_split="train", eval_split="validation")
        model = train_baseline(
            records,
            threshold=self.settings.decision_threshold,
            random_seed=self.settings.random_seed,
            dataset_names=dataset_names,
        )
        save_model(model, self.settings.model_path, self.settings.model_metadata_path)
        logger.info(
            "Trained model %s on %d usable records (%d labels)",
            model.metadata["version"],
            model.metadata["n_usable_train"],
            len(model.labels),
        )
        return model

    def train_development(self) -> TrainedModel:
        records = self.datasets.development_records()
        names = sorted({record.get("source", "unknown") for record in records})
        return self._train_for_records(records, names)

    def train_upload(self, token: str) -> TrainedModel:
        records = self.datasets.load_upload(token)
        names = sorted({record.get("source", "upload") for record in records})
        return self._train_for_records(records, names)

    def train(self, source: str, upload_token: str | None) -> TrainedModel:
        if not self.settings.allow_training:
            raise TrainingDisabledError(
                "Training is disabled in this deployment (BIASLENS_ALLOW_TRAINING=false)."
            )
        if not self._lock.acquire(blocking=False):
            raise TrainingInProgressError("A training run is already in progress.")
        try:
            if source == "development":
                return self.train_development()
            if source == "upload":
                if not upload_token:
                    raise DatasetValidationError(
                        "upload_token is required when source='upload'."
                    )
                return self.train_upload(upload_token)
            raise DatasetValidationError(f"Unknown training source: {source!r}")
        except ModelTrainingError:
            raise
        finally:
            self._lock.release()

    def training_available(self) -> bool:
        return bool(self.settings.allow_training)

    def model_files_exist(self) -> bool:
        return Path(self.settings.model_path).exists()
