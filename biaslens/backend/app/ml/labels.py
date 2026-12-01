"""Stable label identifiers shared by the ML pipeline, API, and frontend."""

from __future__ import annotations

BIAS_LABELS: tuple[str, ...] = (
    "confirmation_bias",
    "anchoring_bias",
    "availability_heuristic",
    "overconfidence_bias",
    "in_group_bias",
    "sunk_cost_fallacy",
)

OUTCOME_LABELS: tuple[str, ...] = (
    "no_clear_bias",
    "insufficient_context",
)

# ``no_clear_bias`` and ``insufficient_context`` are outcomes, not trained
# categories.  ``no_clear_bias`` examples are still used as all-negative
# training examples so the bias classifiers see balanced negatives.
MODEL_LABELS: tuple[str, ...] = BIAS_LABELS

ALL_LABELS: tuple[str, ...] = BIAS_LABELS + OUTCOME_LABELS

LABEL_NAMES: dict[str, str] = {
    "confirmation_bias": "Confirmation bias",
    "anchoring_bias": "Anchoring bias",
    "availability_heuristic": "Availability heuristic",
    "overconfidence_bias": "Overconfidence bias",
    "in_group_bias": "In-group bias",
    "sunk_cost_fallacy": "Sunk-cost fallacy",
    "no_clear_bias": "No clear bias detected",
    "insufficient_context": "Insufficient context",
}

LABEL_SHORT_DESCRIPTIONS: dict[str, str] = {
    "confirmation_bias": (
        "Favoring information that supports an existing belief while neglecting "
        "contradictory evidence."
    ),
    "anchoring_bias": (
        "Giving disproportionate weight to an initial value, estimate, or piece of "
        "information."
    ),
    "availability_heuristic": (
        "Judging likelihood or frequency based disproportionately on examples that are "
        "easy to recall."
    ),
    "overconfidence_bias": (
        "Expressing greater certainty than the available evidence reasonably supports."
    ),
    "in_group_bias": (
        "Favoring people perceived as members of one's own group."
    ),
    "sunk_cost_fallacy": (
        "Continuing a decision or investment primarily because of resources already "
        "spent rather than its expected future value."
    ),
    "no_clear_bias": (
        "No category passed its decision threshold. This is not a certificate that the "
        "reasoning is unbiased."
    ),
    "insufficient_context": (
        "The supplied text is too short or lacks enough reasoning to support a reliable "
        "assessment."
    ),
}

# Keys sometimes found in external datasets. Mapping is explicit and conservative.
EXTERNAL_LABEL_ALIASES: dict[str, str] = {
    "confirmation bias": "confirmation_bias",
    "confirmation_bias": "confirmation_bias",
    "anchoring bias": "anchoring_bias",
    "anchoring": "anchoring_bias",
    "anchoring_bias": "anchoring_bias",
    "availability heuristic": "availability_heuristic",
    "availability bias": "availability_heuristic",
    "availability_heuristic": "availability_heuristic",
    "overconfidence bias": "overconfidence_bias",
    "overconfidence": "overconfidence_bias",
    "overconfidence_bias": "overconfidence_bias",
    "in-group bias": "in_group_bias",
    "ingroup bias": "in_group_bias",
    "in_group_bias": "in_group_bias",
    "sunk cost fallacy": "sunk_cost_fallacy",
    "sunk cost": "sunk_cost_fallacy",
    "sunk-cost fallacy": "sunk_cost_fallacy",
    "sunk_cost_fallacy": "sunk_cost_fallacy",
    "no clear bias": "no_clear_bias",
    "no_clear_bias": "no_clear_bias",
    "insufficient context": "insufficient_context",
    "insufficient_context": "insufficient_context",
}


def normalize_label(raw: str) -> str | None:
    """Return a stable label ID or ``None`` when the label is unknown.

    Unknown labels are never silently coerced.
    """
    key = str(raw).strip().lower()
    if key in ALL_LABELS:
        return key
    return EXTERNAL_LABEL_ALIASES.get(key.replace("-", " ").strip())


def display_name(label: str) -> str:
    return LABEL_NAMES.get(label, label.replace("_", " ").title())
