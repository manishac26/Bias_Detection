"""Deterministic, bias-specific explanations with an optional LLM supplement."""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from app.schemas.analysis import Explanation
from app.services.knowledge_service import KnowledgeService
from app.services.llm_provider import LLMProvider

_QUOTE_RE = re.compile(r'["\u201c](.{3,300}?)["\u201d]')


class LLMItem(BaseModel):
    label: str
    why: str = Field(min_length=1)
    impact: str = Field(min_length=1)
    alternative_interpretation: str = Field(min_length=1)
    recommendation: str = Field(min_length=1)
    limitations: str = Field(min_length=1)


class LLMResponse(BaseModel):
    items: list[LLMItem]


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def _quotes_are_grounded(source_text: str, generated_text: str) -> bool:
    source = _normalize(source_text)
    for match in _QUOTE_RE.finditer(generated_text):
        quote = _normalize(match.group(1))
        if quote and quote not in source:
            return False
    return True


class ExplanationService:
    def __init__(
        self,
        knowledge: KnowledgeService,
        provider: LLMProvider | None = None,
    ) -> None:
        self.knowledge = knowledge
        self.provider = provider

    def _confidence_phrase(self, prediction: dict) -> str:
        if prediction.get("probability") is None:
            return (
                "a derived outcome from the six bias scores, not a direct "
                "calibrated class probability"
            )
        probability = float(prediction["probability"])
        threshold = float(prediction.get("threshold", 0.5))
        if prediction.get("calibrated") and prediction.get("confidence") is not None:
            return (
                f"calibrated confidence {probability:.0%} against a decision threshold "
                f"of {threshold:.2f}"
            )
        return (
            f"uncalibrated model score {probability:.0%} against a decision threshold "
            f"of {threshold:.2f}"
        )

    def _template(self, prediction: dict) -> Explanation:
        label = prediction["label"]
        name = prediction.get("name", label)
        entry = self.knowledge.get(label) or {}
        evidence = prediction.get("evidence") or []
        quote = evidence[0]["quote"] if evidence else None
        confidence = self._confidence_phrase(prediction)

        if label == "no_clear_bias":
            return Explanation(
                summary="No clear bias pattern detected.",
                why=(
                    "No supported bias category passed its decision threshold. The "
                    "reasoning may be balanced, or the relevant textual cues may not be "
                    "present. This is a limited negative result, not a certificate of "
                    "objectivity."
                ),
                impact=(
                    "Treating a negative result as proof of unbiased reasoning could "
                    "reduce appropriate scrutiny."
                ),
                alternative_interpretation=(
                    "The classifier may have missed a pattern that is implied, "
                    "context-dependent, or expressed in unfamiliar language."
                ),
                recommendation=(
                    "Continue with ordinary decision review: state the criteria, "
                    "alternatives, uncertainty, and evidence that would change the "
                    "decision."
                ),
                limitations=(
                    f"This result reflects a text-pattern classifier ({confidence}). "
                    "It cannot certify that the reasoning is unbiased."
                ),
                generated_by="template",
                sources=[],
            )

        if label == "insufficient_context":
            return Explanation(
                summary="Not enough context for a reliable assessment.",
                why=prediction.get(
                    "context_reason",
                    "The supplied text is too short or too vague for a reliable assessment.",
                ),
                impact=(
                    "Any bias label applied here would be unreliable and could create "
                    "false confidence."
                ),
                alternative_interpretation=(
                    "A short statement may be part of a richer discussion that was not "
                    "supplied."
                ),
                recommendation=(
                    "Add the reasoning, supporting evidence, alternatives considered, "
                    "and decision criteria, then analyze again."
                ),
                limitations="No classifier prediction was made for this input.",
                generated_by="rule",
                sources=[],
            )

        pattern = entry.get(
            "typical_pattern",
            "The wording resembles a reasoning shortcut associated with this category.",
        )
        if quote:
            why = (
                f'The highlighted text "{quote}" contains wording that the model '
                f"associates with {name.lower()}. {pattern}"
            )
        else:
            why = (
                "The model score passed the decision threshold for this category, but a "
                "reliable sentence-level evidence span could not be isolated. Treat the "
                f"signal as uncertain. {pattern}"
            )

        counterexamples = entry.get("counterexamples") or []
        alternative = (
            counterexamples[0]
            if counterexamples
            else (
                "The same wording can reflect legitimate reasoning, context that was "
                "not supplied, or a deliberate rhetorical choice rather than a bias."
            )
        )
        techniques = entry.get("review_techniques") or []
        recommendation = entry.get(
            "recommendation",
            "Test the reasoning against explicit criteria, alternatives, and "
            "disconfirming evidence.",
        )
        if techniques:
            recommendation = f"{recommendation} Technique: {techniques[0]}"

        return Explanation(
            summary=f"Potential {name.lower()} pattern.",
            why=why,
            impact=entry.get(
                "potential_impact",
                "The reasoning pattern could lead to an important consideration being "
                "underweighted.",
            ),
            alternative_interpretation=alternative,
            recommendation=recommendation,
            limitations=(
                f"This is a probabilistic text-pattern assessment ({confidence}), not a "
                "diagnosis. The model can miss context, irony, or unstated evidence; "
                "influential words are not causal proof."
            ),
            generated_by="template",
            sources=entry.get("sources", []),
        )

    def explain(
        self,
        *,
        scenario: str,
        reasoning: str,
        predictions: list[dict[str, Any]],
    ) -> tuple[dict[str, Explanation], list[str], bool]:
        """Return (explanations by label, warnings, llm_used)."""
        explanations = {
            prediction["label"]: self._template(prediction) for prediction in predictions
        }
        warnings: list[str] = []
        bias_predictions = [
            prediction
            for prediction in predictions
            if prediction["label"]
            not in {"no_clear_bias", "insufficient_context"}
        ]

        if not bias_predictions:
            warnings.append(
                "Explanations were generated from deterministic, bias-specific templates."
            )
            return explanations, warnings, False

        if self.provider is None or not self.provider.available:
            warnings.append(
                "No LLM explanation provider is configured; explanations use "
                "deterministic, bias-specific templates."
            )
            return explanations, warnings, False

        payload = {
            "input": {"scenario": scenario, "reasoning": reasoning},
            "predictions": [
                {
                    "label": prediction["label"],
                    "name": prediction.get("name", prediction["label"]),
                    "probability": prediction.get("probability"),
                    "calibrated": prediction.get("calibrated"),
                    "threshold": prediction.get("threshold"),
                    "evidence": [
                        span.get("quote") for span in (prediction.get("evidence") or [])
                    ],
                    "evidence_uncertain": prediction.get("evidence_uncertain", False),
                }
                for prediction in bias_predictions
            ],
            "definitions": {
                prediction["label"]: {
                    key: value
                    for key, value in (self.knowledge.get(prediction["label"]) or {}).items()
                    if key
                    in {
                        "definition",
                        "typical_pattern",
                        "counterexamples",
                        "recommendation",
                        "potential_impact",
                    }
                }
                for prediction in bias_predictions
            },
        }

        raw = self.provider.generate(payload)
        if raw is None:
            warnings.append(
                "The optional LLM explanation provider was unavailable or returned an "
                "unusable response; deterministic templates were used instead."
            )
            return explanations, warnings, False

        try:
            parsed = LLMResponse.model_validate(raw)
        except ValidationError:
            warnings.append(
                "The optional LLM explanation provider returned malformed JSON; "
                "deterministic templates were used instead."
            )
            return explanations, warnings, False

        source_text = f"{scenario}\n{reasoning}"
        expected = {prediction["label"] for prediction in bias_predictions}
        seen: set[str] = set()
        llm_used = False
        for item in parsed.items:
            if item.label not in expected:
                warnings.append(
                    f"The LLM returned an unexpected label '{item.label}', which was ignored."
                )
                continue
            if item.label in seen:
                warnings.append(
                    f"The LLM returned duplicate explanations for '{item.label}'; the "
                    "first valid one was used."
                )
                continue
            seen.add(item.label)
            generated_fields = " ".join(
                [
                    item.why,
                    item.impact,
                    item.alternative_interpretation,
                    item.recommendation,
                    item.limitations,
                ]
            )
            if not _quotes_are_grounded(source_text, generated_fields):
                warnings.append(
                    f"The LLM explanation for '{item.label}' contained a quotation that "
                    "was not present in the input; the deterministic template was kept."
                )
                continue

            template = explanations[item.label]
            explanations[item.label] = Explanation(
                summary=template.summary,
                why=item.why,
                impact=item.impact,
                alternative_interpretation=item.alternative_interpretation,
                recommendation=item.recommendation,
                limitations=item.limitations,
                generated_by="llm",
                ai_generated=True,
                sources=template.sources,
            )
            llm_used = True

        missing = expected - seen
        if missing:
            warnings.append(
                "The LLM did not provide usable explanations for: "
                + ", ".join(sorted(missing))
                + ". Deterministic templates were retained for those labels."
            )
        if llm_used:
            warnings.append(
                "Some explanations were generated by an external LLM and are not "
                "independently verified evidence. Synthetic verification applies to the "
                "classifier predictions and evidence only."
            )
        else:
            warnings.append(
                "The optional LLM output was rejected; deterministic templates were used."
            )
        return explanations, warnings, llm_used
