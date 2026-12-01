from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.analysis import AnalysisRequest, AnalysisResponse
from app.services.model_service import ModelUnavailableError

router = APIRouter(tags=["analysis"])


@router.post("/analyze", response_model=AnalysisResponse)
def analyze(
    payload: AnalysisRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AnalysisResponse:
    service = request.app.state.analysis_service
    try:
        return service.analyze(payload, db)
    except ModelUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail=(
                "The classifier is not available. Train a model with "
                "POST /api/model/train or run scripts/train_model.py. "
                f"Detail: {exc}"
            ),
        ) from exc
