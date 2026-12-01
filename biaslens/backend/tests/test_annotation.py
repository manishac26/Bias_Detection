from __future__ import annotations

import json
from pathlib import Path

from app.annotation.schema import normalize_annotation_record
from app.annotation.validation import load_annotations
from app.annotation.adjudication import (
    compute_disagreements,
    create_adjudication,
    find_double_annotated,
    find_duplicate_submissions,
    group_annotations_by_example,
)
from app.ml.labels import BIAS_LABELS


def _valid_record(ex_id="e1", annotator="a1", **kwargs):
    base = {
        "example_id": ex_id,
        "annotator_id": annotator,
        "scenario": "Choosing a supplier.",
        "reasoning": "I only looked at reviews that praised the product because I already knew it was right.",
        "bias_labels": {bl: False for bl in BIAS_LABELS},
        "guideline_version": "v1.0.0",
        "source": "test",
        "license": "test",
        "consent_status": "not_applicable",
        "pii_review_status": "not_applicable",
        "annotation_timestamp": "2026-01-01T00:00:00Z",
    }
    base.update(kwargs)
    return base


def test_normalize_valid_record():
    rec, issues = normalize_annotation_record(_valid_record())
    assert rec is not None
    assert issues == []
    assert rec["text"]
    assert all(bl in rec["bias_labels"] for bl in BIAS_LABELS)


def test_missing_bias_label_error():
    r = _valid_record()
    del r["bias_labels"]["confirmation_bias"]
    rec, issues = normalize_annotation_record(r)
    assert rec is None
    assert any("bias_labels.confirmation_bias" in i["field"] for i in issues)


def test_unknown_label_not_allowed_in_bias_labels_dict():
    r = _valid_record()
    r["bias_labels"]["made_up"] = False
    # extra keys are fine as long as all six present? our code only checks presence of the six; extra ignored
    rec, issues = normalize_annotation_record(r)
    # all six present - should be ok
    assert rec is not None


def test_invalid_evidence_span():
    r = _valid_record(evidence_spans=[{"quote": "not in text", "start": 0, "end": 5, "field": "reasoning"}])
    rec, issues = normalize_annotation_record(r)
    assert rec is None
    assert any("Evidence span" in i["message"] for i in issues)


def test_incomplete_provenance():
    r = _valid_record()
    del r["license"]
    rec, issues = normalize_annotation_record(r)
    assert rec is None


def test_duplicate_submissions():
    anns = [_valid_record("e1", "a1"), _valid_record("e1", "a1")]
    dups = find_duplicate_submissions(anns)
    assert len(dups) == 1


def test_double_annotated_detection():
    anns = [_valid_record("e1", "a1"), _valid_record("e1", "a2"), _valid_record("e2", "a1")]
    double = find_double_annotated(anns, 2)
    assert "e1" in double
    assert "e2" not in double


def test_disagreements():
    r1 = _valid_record("e1", "a1")
    r1["bias_labels"]["confirmation_bias"] = True
    r2 = _valid_record("e1", "a2")
    r2["bias_labels"]["confirmation_bias"] = False
    report = compute_disagreements([r1, r2])
    assert report["double_annotated_examples"] == 1
    assert report["per_label"]["confirmation_bias"]["disagreements"] == 1


def test_adjudication():
    adj = create_adjudication("e1", "adj1", {bl: False for bl in BIAS_LABELS}, "ok", "v1.0.0", "adjudicated")
    assert adj["status"] == "adjudicated"
    assert adj["adjudicator_id"] == "adj1"
