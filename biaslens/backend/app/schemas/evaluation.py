"""Schemas for model evaluation and dataset validation."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class MetricSet(BaseModel):
    precision: float
    recall: float
    f1: float


class ConfusionCounts(BaseModel):
    tp: int
    fp: int
    fn: int
    tn: int


class PerClassMetric(BaseModel):
    label: str
    name: str
    precision: float
    recall: float
    f1: float
    support: int
    predicted: int
    confusion: ConfusionCounts


class OutcomeMetric(BaseModel):
    definition: str
    precision: float
    recall: float
    f1: float
    accuracy: float
    support_positive: int
    support_negative: int
    confusion: ConfusionCounts


class EvidenceEvaluation(BaseModel):
    evaluated: bool
    hit_rate: float | None = None
    examples_checked: int = 0
    note: str


class EvaluationResponse(BaseModel):
    available: bool
    notice: str | None = None
    model_version: str | None = None
    evaluated_at: datetime | None = None
    dataset: str | None = None
    split: str | None = None
    synthetic: bool | None = None
    n_examples: int | None = None
    n_excluded_insufficient_context: int = 0
    labels: list[str] = Field(default_factory=list)
    outcome_labels: list[str] = Field(default_factory=list)
    threshold: float | None = None
    thresholds: dict[str, float] = Field(default_factory=dict)
    dataset_sha256: str | None = None
    records_sha256: str | None = None
    split_sha256: str | None = None
    model_artifact_sha256: str | None = None
    model_training_dataset_fingerprint: str | None = None
    macro: MetricSet | None = None
    micro: MetricSet | None = None
    outcome: OutcomeMetric | None = None
    per_class: list[PerClassMetric] = Field(default_factory=list)
    evidence: EvidenceEvaluation | None = None
    warnings: list[str] = Field(default_factory=list)


class DatasetIssue(BaseModel):
    row: int | None = None
    field: str | None = None
    message: str
    severity: Literal["error", "warning"] = "error"


class DatasetPreview(BaseModel):
    text: str
    labels: list[str]
    split: str | None = None


class DatasetValidationResponse(BaseModel):
    valid: bool
    filename: str | None = None
    rows: int = 0
    columns: list[str] = Field(default_factory=list)
    label_counts: dict[str, int] = Field(default_factory=dict)
    split_counts: dict[str, int] = Field(default_factory=dict)
    duplicate_count: int = 0
    errors: list[DatasetIssue] = Field(default_factory=list)
    warnings: list[DatasetIssue] = Field(default_factory=list)
    preview: list[DatasetPreview] = Field(default_factory=list)
    upload_token: str | None = None
    message: str


class TrainRequest(BaseModel):
    source: Literal["development", "upload"] = "development"
    upload_token: str | None = None


class TrainResponse(BaseModel):
    status: Literal["trained", "rejected", "disabled"]
    model_version: str | None = None
    demo_mode: bool = True
    n_train: int = 0
    n_validation: int = 0
    labels: list[str] = Field(default_factory=list)
    calibration: str | None = None
    trained_at: datetime | None = None
    warnings: list[str] = Field(default_factory=list)
    message: str
