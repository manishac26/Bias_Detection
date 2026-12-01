"""Genuine multi-label evaluation utilities (no fabricated metrics)."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Iterable

import numpy as np
from sklearn.metrics import precision_recall_fscore_support

from app.ml.classifier import TrainedModel, predict_scores
from app.ml.explain import locate_evidence
from app.ml.labels import BIAS_LABELS, LABEL_NAMES
from app.ml.text import analysis_text_from_record

_TOKEN = re.compile(r"[a-z0-9']+")


class EvaluationError(ValueError):
    pass


def _safe_f1(precision: float, recall: float) -> float:
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def _evidence_matches(predicted: str, gold: str) -> bool:
    predicted_norm = " ".join(predicted.lower().split())
    gold_norm = " ".join(gold.lower().split())
    if predicted_norm in gold_norm or gold_norm in predicted_norm:
        return True
    predicted_tokens = set(_TOKEN.findall(predicted_norm))
    gold_tokens = set(_TOKEN.findall(gold_norm))
    return len(predicted_tokens & gold_tokens) >= 2


def evaluate_model(
    model: TrainedModel,
    records: Iterable[dict],
    *,
    split: str = "test",
    dataset_name: str = "unknown",
    synthetic: bool | None = None,
    threshold_override: float | None = None,
) -> dict:
    records = list(records)
    split_records = [record for record in records if record.get("split") == split]
    eligible_labels = set(BIAS_LABELS) | {"no_clear_bias"}
    eval_records = [
        record
        for record in split_records
        if record.get("labels")
        and all(label in eligible_labels for label in record.get("labels", []))
    ]
    excluded_insufficient = sum(
        1
        for record in split_records
        if set(record.get("labels") or []) == {"insufficient_context"}
    )
    if not eval_records:
        raise EvaluationError(
            f"No evaluable bias or no-clear records in split {split!r}."
        )

    thresholds = {
        label: float(
            threshold_override if threshold_override is not None else model.thresholds[label]
        )
        for label in model.labels
    }
    labels = model.labels
    label_index = {label: index for index, label in enumerate(labels)}

    y_true = np.zeros((len(eval_records), len(labels)), dtype=int)
    y_pred = np.zeros_like(y_true)
    prediction_cache: list[dict[str, dict[str, float]]] = []

    for row, record in enumerate(eval_records):
        for label in record.get("labels", []):
            if label in label_index:
                y_true[row, label_index[label]] = 1
        scores = predict_scores(model, analysis_text_from_record(record))
        prediction_cache.append(scores)
        for label in labels:
            if scores[label]["probability"] >= thresholds[label]:
                y_pred[row, label_index[label]] = 1

    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, average=None, zero_division=0
    )
    macro = precision_recall_fscore_support(
        y_true, y_pred, average="macro", zero_division=0
    )
    micro = precision_recall_fscore_support(
        y_true, y_pred, average="micro", zero_division=0
    )

    per_class = []
    for index, label in enumerate(labels):
        tp = int(np.sum((y_true[:, index] == 1) & (y_pred[:, index] == 1)))
        fp = int(np.sum((y_true[:, index] == 0) & (y_pred[:, index] == 1)))
        fn = int(np.sum((y_true[:, index] == 1) & (y_pred[:, index] == 0)))
        tn = int(np.sum((y_true[:, index] == 0) & (y_pred[:, index] == 0)))
        per_class.append(
            {
                "label": label,
                "name": LABEL_NAMES.get(label, label),
                "precision": float(precision[index]),
                "recall": float(recall[index]),
                "f1": float(f1[index]),
                "support": int(support[index]),
                "predicted": int(np.sum(y_pred[:, index])),
                "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
            }
        )

    bias_indices = [label_index[label] for label in BIAS_LABELS if label in label_index]
    outcome_tp = outcome_fp = outcome_fn = outcome_tn = 0
    for row in range(len(eval_records)):
        gold_bias = bool(np.any(y_true[row, bias_indices])) if bias_indices else False
        predicted_bias = bool(np.any(y_pred[row, bias_indices])) if bias_indices else False
        if gold_bias and predicted_bias:
            outcome_tp += 1
        elif predicted_bias and not gold_bias:
            outcome_fp += 1
        elif gold_bias and not predicted_bias:
            outcome_fn += 1
        else:
            outcome_tn += 1
    outcome_precision = (
        outcome_tp / (outcome_tp + outcome_fp)
        if outcome_tp + outcome_fp
        else 0.0
    )
    outcome_recall = (
        outcome_tp / (outcome_tp + outcome_fn)
        if outcome_tp + outcome_fn
        else 0.0
    )
    outcome_f1 = _safe_f1(outcome_precision, outcome_recall)
    outcome_accuracy = (
        (outcome_tp + outcome_tn) / len(eval_records) if eval_records else 0.0
    )

    # Evidence-localization check on examples that have gold evidence spans.
    checked = 0
    hits = 0
    for row, record in enumerate(eval_records):
        gold_spans = record.get("evidence_spans") or []
        if not gold_spans:
            continue
        for label in labels:
            if not y_true[row, label_index[label]] or not y_pred[row, label_index[label]]:
                continue
            location = locate_evidence(
                model,
                record.get("scenario", ""),
                record.get("reasoning", record.get("text", "")),
                label,
            )
            if not location.spans:
                checked += 1
                continue
            checked += 1
            if any(
                _evidence_matches(span["quote"], gold)
                for span in location.spans
                for gold in gold_spans
            ):
                hits += 1

    if synthetic is None:
        synthetic = all(
            record.get("synthetic")
            or str(record.get("source", "")).lower().startswith("synthetic")
            for record in eval_records
        )

    warnings = []
    if synthetic:
        warnings.append(
            "All evaluation examples are synthetic or illustrative. These metrics "
            "verify the pipeline and must not be presented as real-world performance."
        )
    if len(eval_records) < 30:
        warnings.append(
            f"Only {len(eval_records)} evaluation examples are available; estimates "
            "are unstable."
        )
    if excluded_insufficient:
        warnings.append(
            f"{excluded_insufficient} insufficient_context example(s) were excluded "
            "because that outcome is decided by deterministic rules, not the model."
        )
    small_support = [
        item["label"]
        for item in per_class
        if item["support"] and item["support"] < 5
    ]
    if small_support:
        warnings.append(
            "Per-label test support is below 5 for: "
            + ", ".join(small_support)
            + ". Treat those per-label estimates as descriptive only."
        )
    if outcome_fn or outcome_fp:
        warnings.append(
            "Outcome metrics treat any predicted bias as 'bias_detected' and the "
            "absence of a predicted bias as 'no_clear_bias'; they are not a "
            "calibrated probability."
        )
    threshold_source = model.metadata.get("threshold_selection", {}).get(
        "method", "fixed before evaluation"
    )
    warnings.append(
        f"Decision thresholds: {threshold_source}. The test split was not used to "
        "choose thresholds."
    )

    return {
        "model_version": model.metadata.get("version", "unknown"),
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": dataset_name,
        "split": split,
        "synthetic": bool(synthetic),
        "n_examples": len(eval_records),
        "n_excluded_insufficient_context": excluded_insufficient,
        "labels": labels,
        "outcome_labels": ["no_clear_bias", "insufficient_context"],
        "threshold": min(thresholds.values()) if thresholds else None,
        "thresholds": thresholds,
        "macro": {
            "precision": float(macro[0]),
            "recall": float(macro[1]),
            "f1": float(macro[2]),
        },
        "micro": {
            "precision": float(micro[0]),
            "recall": float(micro[1]),
            "f1": float(micro[2]),
        },
        "outcome": {
            "definition": (
                "Binary application-level outcome: any gold bias label vs "
                "no_clear_bias; any predicted bias above threshold vs no predicted bias."
            ),
            "precision": float(outcome_precision),
            "recall": float(outcome_recall),
            "f1": float(outcome_f1),
            "accuracy": float(outcome_accuracy),
            "support_positive": int(outcome_tp + outcome_fn),
            "support_negative": int(outcome_tn + outcome_fp),
            "confusion": {
                "tp": outcome_tp,
                "fp": outcome_fp,
                "fn": outcome_fn,
                "tn": outcome_tn,
            },
        },
        "per_class": per_class,
        "evidence": {
            "evaluated": checked > 0,
            "hit_rate": (hits / checked) if checked else None,
            "examples_checked": checked,
            "note": (
                "Approximate overlap between predicted evidence and gold synthetic "
                "spans. This is a localization check, not a measure of explanation "
                "quality or causal validity."
            ),
        },
        "warnings": warnings,
    }


def summarize_for_console(result: dict) -> str:
    macro = result["macro"]
    micro = result["micro"]
    lines = [
        f"Model: {result['model_version']}",
        f"Dataset: {result['dataset']} | split={result['split']} | "
        f"n={result['n_examples']} | synthetic={result['synthetic']}",
        f"Macro F1: {macro['f1']:.3f} | Micro F1: {micro['f1']:.3f}",
        f"Outcome F1: {result['outcome']['f1']:.3f} | "
        f"accuracy: {result['outcome']['accuracy']:.3f}",
        "Per class:",
    ]
    for item in result["per_class"]:
        lines.append(
            f"  {item['label']:<24} P={item['precision']:.3f} "
            f"R={item['recall']:.3f} F1={item['f1']:.3f} support={item['support']}"
        )
    if result["evidence"]["evaluated"]:
        lines.append(
            f"Evidence overlap (synthetic check): "
            f"{result['evidence']['hit_rate']:.3f} "
            f"({result['evidence']['examples_checked']} checked)"
        )
    return "\n".join(lines)


__all__ = [
    "EvaluationError",
    "evaluate_model",
    "summarize_for_console",
    "_safe_f1",
]
