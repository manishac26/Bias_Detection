from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.ml.classifier import ModelTrainingError
from app.ml.dataset import DatasetValidationError
from app.schemas.bias import ModelStatus
from app.schemas.evaluation import TrainRequest, TrainResponse
from app.services.training_service import (
    TrainingDisabledError,
    TrainingInProgressError,
)

router = APIRouter(tags=["model"])


@router.get("/model/status", response_model=ModelStatus)
def model_status(request: Request) -> ModelStatus:
    return ModelStatus.model_validate(request.app.state.model_service.status())


@router.post("/model/train", response_model=TrainResponse)
def train_model(payload: TrainRequest, request: Request) -> TrainResponse:
    settings = request.app.state.settings
    training = request.app.state.training_service

    if not training.training_available():
        return TrainResponse(
            status="disabled",
            message=(
                "Training is disabled in this deployment "
                "(BIASLENS_ALLOW_TRAINING=false). Use scripts/train_model.py in a "
                "controlled environment instead."
            ),
        )

    try:
        model = training.train(payload.source, payload.upload_token)
    except TrainingDisabledError as exc:
        return TrainResponse(status="disabled", message=str(exc))
    except TrainingInProgressError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except (DatasetValidationError, ModelTrainingError) as exc:
        return TrainResponse(status="rejected", message=str(exc))

    request.app.state.model_service.reload()
    metadata = model.metadata
    message = (
        f"Trained {len(metadata['labels'])} labels on "
        f"{metadata['n_usable_train']} usable records."
    )
    if metadata.get("demonstration_mode"):
        message += (
            " Demonstration mode is ON because the training data is synthetic or small."
        )
    return TrainResponse(
        status="trained",
        model_version=metadata.get("version"),
        demo_mode=bool(metadata.get("demonstration_mode", True)),
        n_train=int(metadata.get("n_train", 0)),
        n_validation=int(metadata.get("n_validation", 0)),
        labels=metadata.get("labels", []),
        calibration=metadata.get("calibration"),
        trained_at=metadata.get("trained_at"),
        warnings=metadata.get("warnings", []),
        message=message,
    )
