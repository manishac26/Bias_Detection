"""Persistence and history queries for analyses."""

from __future__ import annotations

from math import ceil

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.db_models import AnalysisRecord


def get_record(db: Session, analysis_id: str) -> AnalysisRecord | None:
    return db.get(AnalysisRecord, analysis_id)


def list_records(
    db: Session,
    *,
    query: str | None = None,
    label: str | None = None,
    page: int = 1,
    page_size: int = 10,
) -> tuple[list[AnalysisRecord], int, int]:
    statement = select(AnalysisRecord).order_by(AnalysisRecord.created_at.desc())
    if query:
        escaped = (
            query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        )
        pattern = f"%{escaped}%"
        statement = statement.where(
            or_(
                AnalysisRecord.scenario.ilike(pattern, escape="\\"),
                AnalysisRecord.reasoning.ilike(pattern, escape="\\"),
            )
        )
    records = list(db.scalars(statement).all())
    if label:
        records = [record for record in records if label in (record.labels or [])]

    total = len(records)
    pages = max(1, ceil(total / page_size)) if total else 1
    start = (page - 1) * page_size
    return records[start : start + page_size], total, pages


def delete_record(db: Session, analysis_id: str) -> bool:
    record = db.get(AnalysisRecord, analysis_id)
    if record is None:
        return False
    db.delete(record)
    db.commit()
    return True
