from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.ml.labels import ALL_LABELS
from app.schemas.analysis import (
    AnalysisSummary,
    PaginatedAnalyses,
    StoredAnalysis,
)
from app.services.analysis_repository import (
    delete_record,
    get_record,
    list_records,
)
from app.services.analysis_service import stored_analysis_from_record

router = APIRouter(tags=["history"])


@router.get("/analyses", response_model=PaginatedAnalyses)
def list_analyses(
    request: Request,
    db: Session = Depends(get_db),
    q: str | None = Query(default=None, max_length=200),
    label: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
) -> PaginatedAnalyses:
    if label and label not in ALL_LABELS:
        raise HTTPException(status_code=400, detail=f"Unknown label: {label}")
    records, total, pages = list_records(
        db, query=q, label=label, page=page, page_size=page_size
    )
    items = [AnalysisSummary.model_validate(record.to_summary_dict()) for record in records]
    return PaginatedAnalyses(
        items=items, total=total, page=page, page_size=page_size, pages=pages
    )


@router.get("/analyses/{analysis_id}", response_model=StoredAnalysis)
def get_analysis(
    analysis_id: str, request: Request, db: Session = Depends(get_db)
) -> StoredAnalysis:
    record = get_record(db, analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return stored_analysis_from_record(record)


@router.delete("/analyses/{analysis_id}", status_code=204)
def delete_analysis(
    analysis_id: str, request: Request, db: Session = Depends(get_db)
) -> Response:
    if not delete_record(db, analysis_id):
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return Response(status_code=204)
