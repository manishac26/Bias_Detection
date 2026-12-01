"""Orchestrates context checks, model prediction, evidence, explanations, storage."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.ml.explain import locate_evidence
from app.ml.labels import BIAS_LABELS, LABEL_NAMES
from app.ml.text import analysis_text, assess_context, word_count
from app.models.db_models import AnalysisRecord
from app.schemas.analysis import (
    DISCLAIMER,
    AnalysisRequest,
    AnalysisResponse,
    EvidenceSpan,
    InfluentialTerm,
    Prediction,
    StoredAnalysis,
)
from app.services.explanation_service import ExplanationService
from app.services.knowledge_service import KnowledgeService
from app.services.model_service import ModelService, ModelUnavailableError

logger = logging.getLogger(__name__)


class AnalysisService:
    def __init__(
        self,
        settings: Settings,
        model_service: ModelService,
        knowledge: KnowledgeService,
        explanations: ExplanationService,
    ) -> None:
        self.settings = settings
        self.model_service = model_service
        self.knowledge = knowledge
        self.explanations = explanations

    def _threshold_for(self, label: str) -> float:
        if self.model_service.bundle is None:
            return self.settings.decision_threshold
        return float(
            self.model_service.bundle.thresholds.get(
                label, self.settings.decision_threshold
            )
        )

    def _build_prediction(
        self,
        *,
        label: str,
        scenario: str,
        reasoning: str,
        scores: dict[str, dict[str, float]],
        context_reason: str | None = None,
    ) -> dict:
        name = LABEL_NAMES.get(label, label)
        score = scores.get(label)
        threshold = self._threshold_for(label)
        evidence = []
        uncertain = False
        terms = []
        if label in BIAS_LABELS and self.model_service.bundle is not None:
            location = locate_evidence(
                self.model_service.bundle, scenario, reasoning, label
            )
            evidence = location.spans
            uncertain = location.uncertain
            terms = location.influential_terms
        prediction = {
            "label": label,
            "name": name,
            "raw_score": float(score["raw_score"]) if score else None,
            "probability": float(score["probability"]) if score else None,
            "confidence": (
                float(score["probability"])
                if score and score.get("calibrated")
                else None
            ),
            "calibrated": bool(score and score.get("calibrated")),
            "threshold": threshold,
            "selected": True,
            "evidence": evidence,
            "evidence_uncertain": uncertain,
            "influential_terms": terms,
        }
        if context_reason:
            prediction["context_reason"] = context_reason
        return prediction

    def analyze(self, request: AnalysisRequest, db: Session) -> AnalysisResponse:
        sufficient, context_reason = assess_context(
            request.scenario,
            request.reasoning,
            min_chars=self.settings.min_reasoning_chars,
            min_words=self.settings.min_reasoning_words,
        )

        if not sufficient:
            prediction = self._build_prediction(
                label="insufficient_context",
                scenario=request.scenario,
                reasoning=request.reasoning,
                scores={},
                context_reason=context_reason,
            )
            explanations, explanation_warnings, llm_used = self.explanations.explain(
                scenario=request.scenario,
                reasoning=request.reasoning,
                predictions=[prediction],
            )
            prediction["explanation"] = explanations["insufficient_context"]
            return self._finalize(
                db,
                request,
                outcome="insufficient_context",
                labels=["insufficient_context"],
                predictions=[prediction],
                scores={},
                warnings=[context_reason, *explanation_warnings],
                llm_used=llm_used,
            )

        if not self.model_service.available or self.model_service.bundle is None:
            raise ModelUnavailableError(self.model_service.message)

        text = analysis_text(request.scenario, request.reasoning)
        scores = self.model_service.predict(text)

        selected_biases = [
            label
            for label in BIAS_LABELS
            if label in scores
            and scores[label]["probability"] >= self._threshold_for(label)
        ]

        warnings: list[str] = []
        metadata = self.model_service.metadata or {}
        if metadata.get("demonstration_mode"):
            warnings.append(
                "Demonstration mode: this model was trained on a small synthetic "
                "development dataset. Predictions are illustrative, not validated for "
                "real-world use."
            )
        if not metadata.get("calibrated"):
            warnings.append(
                "Confidence values are uncalibrated logistic scores, not calibrated "
                "probabilities."
            )

        if selected_biases:
            outcome = "bias_detected"
            labels = selected_biases
            predictions = [
                self._build_prediction(
                    label=label,
                    scenario=request.scenario,
                    reasoning=request.reasoning,
                    scores=scores,
                )
                for label in selected_biases
            ]
        else:
            outcome = "no_clear_bias"
            labels = ["no_clear_bias"]
            predictions = [
                self._build_prediction(
                    label="no_clear_bias",
                    scenario=request.scenario,
                    reasoning=request.reasoning,
                    scores=scores,
                )
            ]

        explanations, explanation_warnings, llm_used = self.explanations.explain(
            scenario=request.scenario,
            reasoning=request.reasoning,
            predictions=predictions,
        )
        for prediction in predictions:
            prediction["explanation"] = explanations[prediction["label"]]

        warnings.extend(explanation_warnings)
        if any(prediction["evidence_uncertain"] for prediction in predictions):
            warnings.append(
                "Evidence localization was uncertain for at least one prediction; the "
                "highlighted text may not be the strongest support for the label."
            )
        if outcome == "no_clear_bias":
            warnings.append(
                "No category passed its decision threshold. This is a limited negative "
                "result, not proof that the reasoning is unbiased."
            )

        return self._finalize(
            db,
            request,
            outcome=outcome,
            labels=labels,
            predictions=predictions,
            scores={label: float(value["probability"]) for label, value in scores.items()},
            warnings=warnings,
            llm_used=llm_used,
        )

    def _finalize(
        self,
        db: Session,
        request: AnalysisRequest,
        *,
        outcome: str,
        labels: list[str],
        predictions: list[dict],
        scores: dict[str, float],
        warnings: list[str],
        llm_used: bool,
    ) -> AnalysisResponse:
        prediction_models = [
            Prediction.model_validate(prediction) for prediction in predictions
        ]
        metadata = self.model_service.metadata or {}
        now = datetime.now(timezone.utc)
        analysis_id = str(uuid.uuid4())
        bundle = self.model_service.bundle
        threshold = (
            float(self.settings.decision_threshold)
            if bundle is None
            else min(bundle.thresholds.values())
        )

        response = AnalysisResponse(
            id=analysis_id,
            created_at=now,
            outcome=outcome,
            labels=labels,
            predictions=prediction_models,
            scores=scores,
            warnings=warnings,
            demonstration_mode=bool(metadata.get("demonstration_mode", True)),
            model_version=str(metadata.get("version", "unavailable")),
            model_type=(
                "TF-IDF + one-vs-rest logistic regression"
                if bundle is not None
                else "rule-based context check"
            ),
            calibrated=bool(metadata.get("calibrated", False)),
            threshold=threshold,
            llm_used=llm_used,
            input_summary={
                "scenario_chars": len(request.scenario),
                "reasoning_chars": len(request.reasoning),
                "reasoning_words": word_count(request.reasoning),
            },
            disclaimer=DISCLAIMER,
        )

        record = AnalysisRecord(
            id=analysis_id,
            created_at=now,
            scenario=request.scenario,
            reasoning=request.reasoning,
            alternatives=request.alternatives,
            criteria=request.criteria,
            outcome=outcome,
            labels=labels,
            predictions=[model.model_dump(mode="json") for model in prediction_models],
            scores=scores,
            warnings=warnings,
            model_version=response.model_version,
            demonstration_mode=response.demonstration_mode,
            llm_used=llm_used,
            text_length=len(request.scenario) + len(request.reasoning),
        )
        db.add(record)
        db.commit()
        logger.info(
            "Stored analysis %s (outcome=%s, labels=%s, scenario_chars=%d, "
            "reasoning_chars=%d)",
            analysis_id,
            outcome,
            ",".join(labels),
            len(request.scenario),
            len(request.reasoning),
        )
        return response


def stored_analysis_from_record(record: AnalysisRecord) -> StoredAnalysis:
    return StoredAnalysis(
        id=record.id,
        created_at=record.created_at,
        outcome=record.outcome,
        labels=record.labels or [],
        scenario=record.scenario,
        reasoning=record.reasoning,
        alternatives=record.alternatives,
        criteria=record.criteria,
        predictions=[
            Prediction.model_validate(prediction) for prediction in (record.predictions or [])
        ],
        scores=record.scores or {},
        warnings=record.warnings or [],
        demonstration_mode=record.demonstration_mode,
        model_version=record.model_version,
        llm_used=record.llm_used,
        disclaimer=DISCLAIMER,
    )
