"""SQLAlchemy ORM models."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class AnalysisRecord(Base):
    __tablename__ = "analyses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, index=True, nullable=False
    )

    scenario: Mapped[str] = mapped_column(Text, default="", nullable=False)
    reasoning: Mapped[str] = mapped_column(Text, default="", nullable=False)
    alternatives: Mapped[str | None] = mapped_column(Text, nullable=True)
    criteria: Mapped[str | None] = mapped_column(Text, nullable=True)

    outcome: Mapped[str] = mapped_column(String(64), nullable=False)
    labels: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    predictions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    scores: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    warnings: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    model_version: Mapped[str] = mapped_column(String(128), default="unavailable")
    demonstration_mode: Mapped[bool] = mapped_column(Boolean, default=True)
    llm_used: Mapped[bool] = mapped_column(Boolean, default=False)
    text_length: Mapped[int] = mapped_column(Integer, default=0)

    def to_summary_dict(self) -> dict:
        preview = (self.scenario or self.reasoning or "").strip().replace("\n", " ")
        return {
            "id": self.id,
            "created_at": self.created_at,
            "outcome": self.outcome,
            "labels": self.labels,
            "scenario_preview": preview[:160],
            "demonstration_mode": self.demonstration_mode,
            "model_version": self.model_version,
            "llm_used": self.llm_used,
        }
