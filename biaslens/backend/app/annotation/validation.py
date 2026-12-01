"""Annotation validation and import utilities."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

from app.annotation.schema import normalize_annotation_record


class AnnotationImportError(ValueError):
    pass


def load_annotations_from_jsonl(path: str | Path) -> tuple[list[dict], list[dict]]:
    records: list[dict] = []
    issues: list[dict] = []
    with Path(path).open("r", encoding="utf-8") as f:
        for idx, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError as exc:
                issues.append({"row": idx, "field": None, "message": f"Invalid JSON: {exc.msg}", "severity": "error"})
                continue
            rec, rec_issues = normalize_annotation_record(raw, idx)
            issues.extend(rec_issues)
            if rec is not None:
                records.append(rec)
    return records, issues


def load_annotations_from_csv(path: str | Path) -> tuple[list[dict], list[dict]]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as f:
        return load_annotations_from_csv_handle(f, Path(path).stem)


def load_annotations_from_csv_bytes(content: bytes) -> tuple[list[dict], list[dict]]:
    text = content.decode("utf-8-sig", errors="replace")
    return load_annotations_from_csv_handle(io.StringIO(text), "upload")


def load_annotations_from_csv_handle(handle: Any, default_source: str) -> tuple[list[dict], list[dict]]:
    reader = csv.DictReader(handle)
    records: list[dict] = []
    issues: list[dict] = []
    if not reader.fieldnames:
        issues.append({"row": None, "field": None, "message": "CSV has no header", "severity": "error"})
        return records, issues
    for idx, row in enumerate(reader, start=2):
        # flatten dict of labels if CSV has columns like bias_labels.confirmation_bias
        raw = dict(row)
        rec, rec_issues = normalize_annotation_record(raw, idx)
        issues.extend(rec_issues)
        if rec is not None:
            records.append(rec)
    return records, issues


def load_annotations(path: str | Path) -> tuple[list[dict], list[dict]]:
    suffix = Path(path).suffix.lower()
    if suffix in {".jsonl", ".ndjson"}:
        return load_annotations_from_jsonl(path)
    if suffix == ".csv":
        return load_annotations_from_csv(path)
    if suffix == ".json":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = data.get("annotations") or data.get("records") or []
        records: list[dict] = []
        issues: list[dict] = []
        for idx, item in enumerate(data, start=1):
            rec, rec_issues = normalize_annotation_record(item, idx)
            issues.extend(rec_issues)
            if rec is not None:
                records.append(rec)
        return records, issues
    raise AnnotationImportError(f"Unsupported annotation format: {suffix}")


def export_clean_training_set(annotations: list[dict], adjudications: dict[str, dict] | None = None, min_annotators: int = 1) -> list[dict]:
    """Export clean training-ready examples from annotations/adjudications.
    
    Only includes examples eligible under policy. Adjudicated labels take precedence.
    """
    adjudications = adjudications or {}
    out = []
    for ann in annotations:
        ex_id = ann["example_id"]
        adj = adjudications.get(ex_id)
        if adj:
            if adj.get("status") != "adjudicated":
                continue  # skip unresolved
            labels = adj.get("bias_labels") or ann["bias_labels"]
            rationale = adj.get("rationale") or ann.get("rationale")
        else:
            labels = ann["bias_labels"]
            rationale = ann.get("rationale")
        # Check if all six present
        if not all(bl in labels for bl in BIAS_LABELS if bl in __import__('app.ml.labels', fromlist=['BIAS_LABELS']).BIAS_LABELS):
            continue
        # Skip if insufficient context
        if ann.get("insufficient_context") is True:
            continue
        # Build canonical record
        rec = {
            "example_id": ex_id,
            "text": ann["text"],
            "scenario": ann.get("scenario", ""),
            "reasoning": ann.get("reasoning", ""),
            "labels": [bl for bl, v in labels.items() if v],
            "evidence_spans": ann.get("evidence_spans", []),
            "source": ann.get("source"),
            "source_id": ann.get("source_id"),
            "group_id": ann.get("group_id"),
            "source_row": ann.get("source_row"),
            "license": ann.get("license"),
            "consent_status": ann.get("consent_status"),
            "pii_review_status": ann.get("pii_review_status"),
            "annotation_status": "adjudicated" if adj else ann.get("annotation_status"),
            "guideline_version": ann.get("guideline_version"),
        }
        out.append(rec)
    return out
