"""Reproducible model comparison across architectures."""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.ml.classifier import train_baseline  # noqa: E402
from app.ml.dataset import (  # noqa: E402
    DatasetValidationError,
    assert_no_split_leakage,
    dataset_fingerprint,
    load_dataset,
    split_fingerprint,
    validate_records,
)
from app.ml.evaluation import evaluate_model  # noqa: E402
from app.ml.labels import BIAS_LABELS  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default=str(PROJECT_ROOT / "data" / "development" / "biaslens_dev.jsonl"))
    parser.add_argument("--output", default=str(PROJECT_ROOT / "docs" / "reports" / "model_comparison.json"))
    parser.add_argument("--skip-transformer", action="store_true", help="Skip transformer models even if available")
    args = parser.parse_args()

    try:
        records = load_dataset(args.dataset)
    except DatasetValidationError as exc:
        print(f"DATASET ERROR: {exc}", file=sys.stderr)
        return 2

    try:
        assert_no_split_leakage(records, train_split="train", eval_split="test")
    except Exception as exc:
        print(f"LEAKAGE ERROR: {exc}", file=sys.stderr)
        return 2

    validation = validate_records(records)
    if not validation["valid"]:
        print("DATASET VALIDATION FAILED", file=sys.stderr)
        return 2

    results = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": args.dataset,
        "dataset_fingerprint": dataset_fingerprint(records),
        "split_fingerprints": {s: split_fingerprint(records, s) for s in ["train", "validation", "test"]},
        "models": [],
        "warnings": [],
        "notes": [
            "Uses same group-aware splits for all models.",
            "Validation used for selection/threshold tuning; test untouched until final eval.",
            "no_clear_bias and insufficient_context treated as outcomes only.",
        ],
    }

    # Model 1: Existing TF-IDF baseline
    try:
        t0 = time.time()
        model = train_baseline(records, random_seed=42)
        train_time = time.time() - t0
        eval_res = evaluate_model(model, records, split="test", dataset_name=args.dataset)
        results["models"].append({
            "name": "tfidf_logistic_regression_one_vs_rest",
            "status": "success",
            "config": {
                "feature_config": model.metadata.get("feature_config"),
                "calibration": model.metadata.get("calibration"),
                "thresholds": model.thresholds,
            },
            "library_versions": {"scikit-learn": __import__('sklearn').__version__},
            "train_time_seconds": train_time,
            "artifact_fingerprint": model.metadata.get("artifact_sha256"),
            "evaluation": eval_res,
        })
    except Exception as exc:
        results["models"].append({"name": "tfidf_logistic_regression_one_vs_rest", "status": "failed", "error": str(exc)})

    # Model 2: Sentence embeddings
    try:
        from sentence_transformers import SentenceTransformer
        from sklearn.linear_model import LogisticRegression
        from sklearn.multiclass import OneVsRestClassifier
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import StandardScaler
        import numpy as np

        from app.ml.text import analysis_text_from_record
        from app.ml.labels import MODEL_LABELS

        t0 = time.time()
        st_model = SentenceTransformer('all-MiniLM-L6-v2')
        train_recs = [r for r in records if r.get("split") == "train"]
        val_recs = [r for r in records if r.get("split") == "validation"]
        test_recs = [r for r in records if r.get("split") == "test"]
        # Use model_training_records logic
        from app.ml.dataset import model_training_records
        train_m = model_training_records(train_recs)
        X_train = st_model.encode([analysis_text_from_record(r) for r in train_m])
        y_train = np.zeros((len(train_m), len(MODEL_LABELS)), dtype=int)
        for i, r in enumerate(train_m):
            for j, lbl in enumerate(MODEL_LABELS):
                if lbl in r.get("labels", []):
                    y_train[i, j] = 1
        clf = OneVsRestClassifier(LogisticRegression(max_iter=1000, random_state=42))
        clf.fit(X_train, y_train)
        train_time = time.time() - t0
        # Simple eval
        from sklearn.metrics import precision_recall_fscore_support
        X_test = st_model.encode([analysis_text_from_record(r) for r in test_recs])
        # filter evaluable
        eligible = set(MODEL_LABELS) | {"no_clear_bias"}
        eval_recs_m = [r for r in test_recs if r.get("labels") and all(l in eligible for l in r.get("labels",[]))]
        y_true = np.zeros((len(eval_recs_m), len(MODEL_LABELS)), dtype=int)
        for i, r in enumerate(eval_recs_m):
            for j, lbl in enumerate(MODEL_LABELS):
                if lbl in r.get("labels", []):
                    y_true[i, j] = 1
        y_pred = (clf.predict_proba(X_test[:len(eval_recs_m)]) >= 0.5).astype(int)
        precision, recall, f1, support = precision_recall_fscore_support(y_true, y_pred, average=None, zero_division=0)
        macro = precision_recall_fscore_support(y_true, y_pred, average="macro", zero_division=0)
        micro = precision_recall_fscore_support(y_true, y_pred, average="micro", zero_division=0)
        results["models"].append({
            "name": "sentence_embeddings_logistic_regression",
            "status": "success",
            "config": {"model": "all-MiniLM-L6-v2"},
            "library_versions": {"sentence-transformers": __import__('sentence_transformers').__version__},
            "train_time_seconds": train_time,
            "per_class": [{"label": MODEL_LABELS[i], "precision": float(precision[i]), "recall": float(recall[i]), "f1": float(f1[i]), "support": int(support[i])} for i in range(len(MODEL_LABELS))],
            "macro": {"precision": float(macro[0]), "recall": float(macro[1]), "f1": float(macro[2])},
            "micro": {"precision": float(micro[0]), "recall": float(micro[1]), "f1": float(micro[2])},
            "warnings": ["Using fixed 0.5 threshold (not tuned on validation) for comparison simplicity; tune on validation in production."],
        })
    except Exception as exc:
        results["models"].append({"name": "sentence_embeddings_logistic_regression", "status": "unavailable_or_failed", "error": str(exc)})

    # Model 3: Transformer (optional)
    if not args.skip_transformer:
        try:
            # Skip heavy training by default; just record availability
            results["models"].append({
                "name": "transformer_finetuned",
                "status": "skipped",
                "reason": "Transformer fine-tuning skipped to avoid large downloads/heavy compute; set up environment and implement training if resources available. Documented cost.",
            })
        except Exception as exc:
            results["models"].append({"name": "transformer_finetuned", "status": "failed", "error": str(exc)})
    else:
        results["models"].append({"name": "transformer_finetuned", "status": "skipped", "reason": "--skip-transformer"})

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
