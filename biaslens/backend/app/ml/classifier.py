"""TF-IDF + one-vs-rest logistic-regression baseline with calibration."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

import numpy as np
from scipy.special import expit
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.preprocessing import MultiLabelBinarizer

from app.ml.dataset import (
    dataset_fingerprint,
    dataset_is_synthetic,
    model_training_records,
    split_fingerprint,
)
from app.ml.labels import MODEL_LABELS, OUTCOME_LABELS
from app.ml.text import analysis_text_from_record


class ModelTrainingError(ValueError):
    """Raised when there is not enough usable training data."""


@dataclass
class TrainedModel:
    vectorizer: TfidfVectorizer
    base_classifier: OneVsRestClassifier
    calibrated_classifier: OneVsRestClassifier | None
    mlb: MultiLabelBinarizer
    labels: list[str]
    thresholds: dict[str, float]
    metadata: dict


def _logistic_regression(seed: int) -> LogisticRegression:
    return LogisticRegression(
        C=1.0,
        class_weight="balanced",
        max_iter=2000,
        random_state=seed,
        solver="liblinear",
    )


def _model_version(texts: list[str]) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    digest = hashlib.sha256("\n".join(texts).encode("utf-8")).hexdigest()[:8]
    return f"biaslens-tfidf-lr-{stamp}-{digest}"


def tune_thresholds(
    model: TrainedModel,
    records: Iterable[dict],
    *,
    default: float = 0.5,
    search_space: Iterable[float] | None = None,
) -> tuple[dict[str, float], list[str]]:
    """Choose one global threshold on the validation split only.

    A single threshold is more stable than per-label tuning when the validation
    split is small. The test split is never read. The search starts at 0.30 to
    avoid selecting an extremely permissive cutoff from a handful of examples.
    """
    validation = [
        record for record in records if record.get("split") == "validation"
    ]
    if not validation:
        return {label: float(default) for label in model.labels}, [
            "No validation split was available; all thresholds use the default."
        ]

    scores = [
        predict_scores(model, analysis_text_from_record(record))
        for record in validation
    ]
    truths = [
        {label: label in record.get("labels", []) for label in model.labels}
        for record in validation
    ]
    candidates = list(search_space) if search_space is not None else [
        0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60
    ]
    best = (-1.0, -1.0, float(default))
    for candidate in candidates:
        per_label_f1: list[float] = []
        tp_total = fp_total = fn_total = 0
        for label in model.labels:
            tp = fp = fn = 0
            for score, truth in zip(scores, truths):
                predicted = score[label]["probability"] >= candidate
                actual = truth[label]
                if predicted and actual:
                    tp += 1
                elif predicted and not actual:
                    fp += 1
                elif not predicted and actual:
                    fn += 1
            precision = tp / (tp + fp) if tp + fp else 0.0
            recall = tp / (tp + fn) if tp + fn else 0.0
            f1 = (
                2 * precision * recall / (precision + recall)
                if precision + recall
                else 0.0
            )
            per_label_f1.append(f1)
            tp_total += tp
            fp_total += fp
            fn_total += fn
        macro_f1 = sum(per_label_f1) / len(per_label_f1) if per_label_f1 else 0.0
        micro_precision = tp_total / (tp_total + fp_total) if tp_total + fp_total else 0.0
        micro_recall = tp_total / (tp_total + fn_total) if tp_total + fn_total else 0.0
        micro_f1 = (
            2 * micro_precision * micro_recall / (micro_precision + micro_recall)
            if micro_precision + micro_recall
            else 0.0
        )
        if (macro_f1, micro_f1) > (best[0], best[1]):
            best = (macro_f1, micro_f1, float(candidate))
    chosen = best[2]
    return {label: chosen for label in model.labels}, [
        f"A single decision threshold of {chosen:.2f} was selected on "
        f"{len(validation)} validation example(s) (macro F1 {best[0]:.2f}, "
        f"micro F1 {best[1]:.2f}).",
        "The test split was not used to choose the threshold.",
    ]


def train_baseline(
    records: Iterable[dict],
    *,
    threshold: float = 0.5,
    random_seed: int = 42,
    calibration_cv: int = 3,
    dataset_names: list[str] | None = None,
    tune_on_validation: bool = True,
) -> TrainedModel:
    """Train the multi-label baseline using ONLY the ``train`` split."""
    all_records = list(records)
    train_records = model_training_records(
        [record for record in all_records if record.get("split") == "train"]
    )
    if not train_records:
        raise ModelTrainingError("No labeled training records were found.")

    label_counts = {
        label: sum(1 for record in train_records if label in record["labels"])
        for label in MODEL_LABELS
    }
    total = len(train_records)
    valid_labels = [
        label
        for label in MODEL_LABELS
        if 3 <= label_counts.get(label, 0) <= total - 3
    ]
    warnings: list[str] = []
    for label in MODEL_LABELS:
        if label not in valid_labels:
            warnings.append(
                f"Label '{label}' has {label_counts.get(label, 0)} positive training "
                "example(s) and was excluded (minimum 3 positives and 3 negatives)."
            )
    if len(valid_labels) < 2:
        raise ModelTrainingError(
            "At least two labels need >=3 positive and >=3 negative training examples. "
            f"Usable labels: {valid_labels}. Add more labeled data."
        )

    usable = [
        record
        for record in train_records
        if not record["labels"]
        or any(label in valid_labels for label in record["labels"])
    ]
    texts = [analysis_text_from_record(record) for record in usable]
    label_lists = [
        [label for label in record["labels"] if label in valid_labels]
        for record in usable
    ]

    mlb = MultiLabelBinarizer(classes=valid_labels)
    y = mlb.fit_transform(label_lists)

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        lowercase=True,
        strip_accents="unicode",
        sublinear_tf=True,
        min_df=1,
        max_df=1.0,
        stop_words="english",
        token_pattern=r"(?u)\b\w[\w'-]+\b",
    )
    x = vectorizer.fit_transform(texts)

    base = OneVsRestClassifier(_logistic_regression(random_seed), n_jobs=1)
    base.fit(x, y)

    calibrated: OneVsRestClassifier | None = None
    calibration_name = "none (uncalibrated logistic scores)"
    try:
        calibrated = OneVsRestClassifier(
            CalibratedClassifierCV(
                estimator=_logistic_regression(random_seed),
                method="sigmoid",
                cv=calibration_cv,
            ),
            n_jobs=1,
        )
        calibrated.fit(x, y)
        calibration_name = (
            f"sigmoid (Platt) via CalibratedClassifierCV, {calibration_cv}-fold CV "
            "on the training split"
        )
    except Exception as exc:  # noqa: BLE001 - calibration is best-effort
        calibrated = None
        warnings.append(
            "Probability calibration could not be fitted; confidence values are "
            f"uncalibrated logistic scores. Detail: {type(exc).__name__}."
        )

    version = _model_version(texts)
    synthetic = dataset_is_synthetic(usable)
    thresholds = {label: float(threshold) for label in valid_labels}
    validation_records = [
        record
        for record in all_records
        if record.get("split") == "validation"
        and any(label in valid_labels for label in record.get("labels", []))
    ]
    test_records = [
        record
        for record in all_records
        if record.get("split") == "test"
        and any(label in valid_labels for label in record.get("labels", []))
    ]
    metadata = {
        "model_type": "tfidf_logistic_regression_one_vs_rest",
        "version": version,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "demonstration_mode": synthetic or total < 50,
        "synthetic_training_data": synthetic,
        "datasets": dataset_names or sorted({record.get("source", "unknown") for record in usable}),
        "n_train": total,
        "n_usable_train": len(usable),
        "n_validation": len(validation_records),
        "n_test": len(test_records),
        "labels": valid_labels,
        "outcome_labels": list(OUTCOME_LABELS),
        "excluded_labels": [label for label in MODEL_LABELS if label not in valid_labels],
        "dataset_fingerprint": dataset_fingerprint(all_records),
        "split_fingerprints": {
            split: split_fingerprint(all_records, split)
            for split in ("train", "validation", "test")
        },
        "training_labels_fingerprint": split_fingerprint(usable, "train"),
        "calibration": calibration_name,
        "calibrated": calibrated is not None,
        "thresholds": thresholds,
        "random_seed": random_seed,
        "feature_config": {
            "type": "tfidf",
            "ngram_range": [1, 2],
            "sublinear_tf": True,
            "stop_words": "english",
            "min_df": 1,
        },
        "warnings": warnings
        + (
            ["Trained on synthetic/illustrative data; evaluation metrics do not "
             "represent real-world performance."]
            if synthetic
            else []
        ),
    }
    model = TrainedModel(
        vectorizer=vectorizer,
        base_classifier=base,
        calibrated_classifier=calibrated,
        mlb=mlb,
        labels=valid_labels,
        thresholds=thresholds,
        metadata=metadata,
    )
    if tune_on_validation:
        tuned, tuning_warnings = tune_thresholds(
            model, all_records, default=threshold
        )
        model.thresholds = tuned
        model.metadata["thresholds"] = tuned
        model.metadata["threshold_selection"] = {
            "method": "single global threshold selected on the validation split",
            "search_space": [0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60],
            "default": float(threshold),
            "note": (
                "A global threshold is used because the validation split is small. "
                "The test split was never used for threshold selection."
            ),
        }
        model.metadata["warnings"].extend(tuning_warnings)
    return model


def predict_scores(model: TrainedModel, text: str) -> dict[str, dict[str, float]]:
    """Return raw decision scores and (possibly calibrated) probabilities."""
    x = model.vectorizer.transform([text])
    raw = np.asarray(model.base_classifier.decision_function(x), dtype=float)
    if raw.ndim == 1:
        raw = raw.reshape(1, -1)
    raw_scores = raw[0]

    if model.calibrated_classifier is not None:
        probabilities = np.asarray(model.calibrated_classifier.predict_proba(x), dtype=float)[0]
        calibrated = True
    else:
        probabilities = expit(raw_scores)
        calibrated = False

    return {
        label: {
            "raw_score": float(raw_scores[index]),
            "probability": float(probabilities[index]),
            "calibrated": calibrated,
        }
        for index, label in enumerate(model.labels)
    }


def feature_contributions(
    model: TrainedModel, text: str, label: str, top_k: int = 10
) -> list[tuple[str, float]]:
    """Positive TF-IDF x coefficient contributions for one label.

    These are influential features, not causal explanations.
    """
    if label not in model.labels:
        return []
    index = model.labels.index(label)
    estimator = model.base_classifier.estimators_[index]
    coefficients = np.asarray(estimator.coef_, dtype=float)[0]
    row = model.vectorizer.transform([text]).toarray().ravel()
    names = model.vectorizer.get_feature_names_out()

    contributions = [
        (str(names[feature_index]), float(row[feature_index] * coefficients[feature_index]))
        for feature_index in np.nonzero(row)[0]
    ]
    contributions.sort(key=lambda item: item[1], reverse=True)
    positive = [(term, weight) for term, weight in contributions if weight > 0]
    return positive[:top_k]
