from __future__ import annotations

from pathlib import Path

import pytest

from app.ml.dataset import (
    DatasetValidationError,
    assert_no_split_leakage,
    assign_missing_splits,
    model_training_records,
    normalize_labels,
    record_from_mapping,
)
from app.ml.explain import locate_evidence
from app.ml.labels import MODEL_LABELS
from app.ml.model_store import load_model
from app.ml.text import assess_context, split_sentences

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_split_sentences_returns_exact_offsets():
    text = "First reason. Second reason!\nThird reason?"
    spans = split_sentences(text)
    assert len(spans) == 3
    for start, end, sentence in spans:
        assert text[start:end] == sentence


def test_context_assessment_abstains_on_vague_text():
    sufficient, reason = assess_context(
        "Choosing an option.", "I think so.", min_chars=40, min_words=8
    )
    assert sufficient is False
    assert "too short" in reason


def test_context_assessment_accepts_substantive_reasoning():
    sufficient, reason = assess_context(
        "Choosing a supplier.",
        "We compared three suppliers on cost, reliability, support, and risk before deciding.",
        min_chars=40,
        min_words=8,
    )
    assert sufficient is True
    assert reason == ""


def test_unknown_labels_are_reported_not_coerced():
    labels, unknown = normalize_labels("confirmation_bias|made_up_bias")
    assert labels == ["confirmation_bias"]
    assert unknown == ["made_up_bias"]


def test_evidence_must_be_verbatim():
    record, issues = record_from_mapping(
        {
            "scenario": "A decision.",
            "reasoning": "The actual reasoning text is here.",
            "labels": "confirmation_bias",
            "evidence_spans": "text that is not present",
        }
    )
    assert record is None
    assert any(issue["field"] == "evidence_spans" for issue in issues)


def test_split_assignment_is_deterministic():
    records = [
        {"text": f"Reasoning number {index} with enough words.", "labels": ["no_clear_bias"]}
        for index in range(20)
    ]
    warnings_a = assign_missing_splits(records, seed=7)
    first = [record["split"] for record in records]
    for record in records:
        record["split"] = None
    warnings_b = assign_missing_splits(records, seed=7)
    second = [record["split"] for record in records]
    assert first == second
    assert warnings_a == warnings_b
    assert set(first) == {"train", "validation", "test"}


def test_leakage_detection_rejects_identical_text():
    records = [
        {"text": "same text", "labels": ["no_clear_bias"], "split": "train"},
        {"text": "same text", "labels": ["no_clear_bias"], "split": "test"},
    ]
    with pytest.raises(DatasetValidationError):
        assert_no_split_leakage(records)


def test_scenario_and_group_leakage_are_rejected():
    scenario_records = [
        {
            "text": "first unique text",
            "scenario": "Shared scenario.",
            "labels": ["no_clear_bias"],
            "split": "train",
        },
        {
            "text": "second unique text",
            "scenario": "Shared scenario.",
            "labels": ["no_clear_bias"],
            "split": "test",
        },
    ]
    with pytest.raises(DatasetValidationError):
        assert_no_split_leakage(scenario_records)

    group_records = [
        {
            "text": "first unique text",
            "group_id": "same-template",
            "labels": ["no_clear_bias"],
            "split": "train",
        },
        {
            "text": "second unique text",
            "group_id": "same-template",
            "labels": ["no_clear_bias"],
            "split": "test",
        },
    ]
    with pytest.raises(DatasetValidationError):
        assert_no_split_leakage(group_records)


def test_no_clear_is_an_outcome_not_a_model_label():
    assert "no_clear_bias" not in MODEL_LABELS
    records = [
        {"text": "No clear bias here.", "labels": ["no_clear_bias"], "split": "train"},
        {
            "text": "This has confirmation bias.",
            "labels": ["confirmation_bias"],
            "split": "train",
        },
        {
            "text": "Not enough context.",
            "labels": ["insufficient_context"],
            "split": "test",
        },
    ]
    training = model_training_records(records)
    assert [record["labels"] for record in training] == [[], ["confirmation_bias"]]


def test_evidence_localization_offsets_are_valid():
    model = load_model(PROJECT_ROOT / "models" / "biaslens_baseline.joblib")
    if model is None:
        pytest.skip("Baseline model is not available.")
    reasoning = (
        "We have already spent two million dollars on this project, so we should "
        "keep going even though the forecast is now negative."
    )
    result = locate_evidence(model, "Reviewing a project.", reasoning, "sunk_cost_fallacy")
    assert result.influential_terms
    for span in result.spans:
        field_text = reasoning if span["field"] == "reasoning" else "Reviewing a project."
        assert field_text[span["start"] : span["end"]] == span["quote"]
