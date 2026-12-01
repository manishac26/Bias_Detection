"""Schemas for the bias knowledge base and model status."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class BiasInfo(BaseModel):
    label: str
    name: str
    definition: str
    typical_pattern: str
    example: str
    counterexamples: list[str] = Field(default_factory=list)
    corrective_questions: list[str] = Field(default_factory=list)
    review_techniques: list[str] = Field(default_factory=list)
    potential_impact: str
    recommendation: str
    sources: list[str] = Field(default_factory=list)
    source_note: str | None = None


class BiasListResponse(BaseModel):
    biases: list[BiasInfo]
    note: str


class ModelStatus(BaseModel):
    available: bool
    model_type: str
    version: str
    demonstration_mode: bool
    trained_at: datetime | None = None
    labels: list[str] = Field(default_factory=list)
    calibration: str | None = None
    datasets: list[str] = Field(default_factory=list)
    n_train: int | None = None
    threshold: float = 0.5
    evaluation_available: bool = False
    message: str


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    model_available: bool
    model_demo_mode: bool
    database: str
