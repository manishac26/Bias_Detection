"""Pydantic schemas for analysis requests, predictions, and stored reports."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

MAX_SCENARIO_CHARS = 5000
MAX_REASONING_CHARS = 12000
MAX_OPTIONAL_CHARS = 4000

DISCLAIMER = (
    "BiasLens analyses observable reasoning patterns. It does not diagnose a person, "
    "infer protected characteristics, or establish that a decision is biased. "
    "Predictions are probabilistic, context-dependent, and may be wrong."
)


class AnalysisRequest(BaseModel):
    scenario: str = Field(
        default="",
        max_length=MAX_SCENARIO_CHARS,
        description="The decision situation or question.",
    )
    reasoning: str = Field(
        default="",
        max_length=MAX_REASONING_CHARS,
        description="The user's stated reasoning for the decision.",
    )
    alternatives: str | None = Field(
        default=None,
        max_length=MAX_OPTIONAL_CHARS,
        description="Optional alternative choices considered.",
    )
    criteria: str | None = Field(
        default=None,
        max_length=MAX_OPTIONAL_CHARS,
        description="Optional decision criteria.",
    )

    @model_validator(mode="after")
    def require_input(self) -> "AnalysisRequest":
        if not self.scenario.strip() and not self.reasoning.strip():
            raise ValueError("Provide a decision scenario or reasoning text.")
        return self


class EvidenceSpan(BaseModel):
    field: Literal["scenario", "reasoning"]
    quote: str
    start: int
    end: int
    influence: float = 0.0


class InfluentialTerm(BaseModel):
    term: str
    weight: float = Field(description="TF-IDF value multiplied by the label coefficient.")


class Explanation(BaseModel):
    summary: str
    why: str
    impact: str
    alternative_interpretation: str
    recommendation: str
    limitations: str
    generated_by: Literal["template", "llm", "rule"]
    ai_generated: bool = False
    sources: list[str] = Field(default_factory=list)


class Prediction(BaseModel):
    label: str
    name: str
    raw_score: float | None = Field(
        default=None,
        description="Model decision score; null for rule-based outcome labels.",
    )
    probability: float | None = Field(
        default=None,
        description="Model score or calibrated probability; null for outcome labels.",
    )
    confidence: float | None = Field(
        default=None,
        description="Calibrated confidence when calibration is available, else null.",
    )
    calibrated: bool
    threshold: float
    selected: bool
    evidence: list[EvidenceSpan] = Field(default_factory=list)
    evidence_uncertain: bool = False
    influential_terms: list[InfluentialTerm] = Field(default_factory=list)
    explanation: Explanation


class AnalysisResponse(BaseModel):
    id: str
    created_at: datetime
    outcome: str
    labels: list[str]
    predictions: list[Prediction]
    scores: dict[str, float]
    warnings: list[str] = Field(default_factory=list)
    demonstration_mode: bool
    model_version: str
    model_type: str
    calibrated: bool
    threshold: float
    llm_used: bool = False
    input_summary: dict[str, int] = Field(default_factory=dict)
    disclaimer: str = DISCLAIMER


class AnalysisSummary(BaseModel):
    id: str
    created_at: datetime
    outcome: str
    labels: list[str]
    scenario_preview: str
    demonstration_mode: bool
    model_version: str
    llm_used: bool = False


class PaginatedAnalyses(BaseModel):
    items: list[AnalysisSummary]
    total: int
    page: int
    page_size: int
    pages: int


class StoredAnalysis(BaseModel):
    id: str
    created_at: datetime
    outcome: str
    labels: list[str]
    scenario: str
    reasoning: str
    alternatives: str | None = None
    criteria: str | None = None
    predictions: list[Prediction]
    scores: dict[str, float]
    warnings: list[str]
    demonstration_mode: bool
    model_version: str
    llm_used: bool
    disclaimer: str = DISCLAIMER
