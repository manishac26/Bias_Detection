"""Feature-based evidence localization.

For the TF-IDF baseline, a label's positive logistic coefficients identify
influential n-grams.  We map those n-grams back to sentences in the user's
original fields and return exact character offsets.  Influence is not causation
and the returned text is evidence of a *textual pattern*, not proof of bias.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.ml.classifier import TrainedModel, feature_contributions
from app.ml.text import split_sentences


@dataclass
class EvidenceResult:
    spans: list[dict] = field(default_factory=list)
    influential_terms: list[dict] = field(default_factory=list)
    uncertain: bool = False
    note: str | None = None


def _term_in_sentence(term: str, lower_sentence: str) -> bool:
    if not term:
        return False
    pattern = r"(?<!\w)" + re.escape(term) + r"(?!\w)"
    return re.search(pattern, lower_sentence) is not None


def locate_evidence(
    model: TrainedModel,
    scenario: str,
    reasoning: str,
    label: str,
    *,
    top_k: int = 12,
    max_spans: int = 2,
) -> EvidenceResult:
    text = f"{scenario}\n{reasoning}" if scenario.strip() else reasoning
    contributions = feature_contributions(model, text, label, top_k=top_k)
    if not contributions:
        return EvidenceResult(
            uncertain=True,
            note=(
                "No positively weighted input feature could be identified for this "
                "label, so evidence localization is uncertain."
            ),
        )

    fields: list[tuple[str, str]] = []
    if reasoning.strip():
        fields.append(("reasoning", reasoning))
    if scenario.strip():
        fields.append(("scenario", scenario))

    scored: list[dict] = []
    for field_name, field_text in fields:
        for start, end, sentence in split_sentences(field_text):
            lower_sentence = sentence.lower()
            matched = [
                (term, weight)
                for term, weight in contributions
                if _term_in_sentence(term, lower_sentence)
            ]
            if not matched:
                continue
            score = sum(weight for _, weight in matched)
            if score <= 0:
                continue
            scored.append(
                {
                    "field": field_name,
                    "quote": field_text[start:end],
                    "start": start,
                    "end": end,
                    "influence": round(score, 6),
                    "_terms": [term for term, _ in matched],
                }
            )

    if not scored:
        return EvidenceResult(
            influential_terms=[
                {"term": term, "weight": round(weight, 6)}
                for term, weight in contributions[:8]
            ],
            uncertain=True,
            note=(
                "Influential n-grams were found, but no complete sentence containing "
                "them could be isolated. Treat the evidence location as uncertain."
            ),
        )

    scored.sort(
        key=lambda item: (
            item["influence"],
            1 if item["field"] == "reasoning" else 0,
        ),
        reverse=True,
    )

    spans = [
        {
            "field": item["field"],
            "quote": item["quote"],
            "start": item["start"],
            "end": item["end"],
            "influence": item["influence"],
        }
        for item in scored[:max_spans]
    ]

    return EvidenceResult(
        spans=spans,
        influential_terms=[
            {"term": term, "weight": round(weight, 6)}
            for term, weight in contributions[:8]
        ],
        uncertain=False,
        note=None,
    )
