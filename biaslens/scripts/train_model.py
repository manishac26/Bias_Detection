"""Train the BiasLens TF-IDF + logistic-regression baseline.

Only the ``train`` split is used. Evaluation examples are never passed to the
trainer. Run from the project root:

    python scripts/train_model.py
    python scripts/train_model.py --dataset data/processed/my_data.jsonl
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.ml.classifier import ModelTrainingError, train_baseline  # noqa: E402
from app.ml.dataset import (  # noqa: E402
    DatasetValidationError,
    assert_no_split_leakage,
    assign_missing_splits,
    load_dataset,
    validate_records,
)
from app.ml.model_store import save_model  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        default=str(PROJECT_ROOT / "data" / "development" / "biaslens_dev.jsonl"),
        help="Canonical JSONL/CSV/JSON dataset path.",
    )
    parser.add_argument(
        "--model",
        default=str(PROJECT_ROOT / "models" / "biaslens_baseline.joblib"),
    )
    parser.add_argument(
        "--metadata",
        default=str(PROJECT_ROOT / "models" / "model_metadata.json"),
    )
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument(
        "--no-tune-thresholds",
        action="store_true",
        help="Keep the default threshold for every label instead of tuning on validation.",
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    try:
        records = load_dataset(args.dataset)
    except DatasetValidationError as exc:
        print(f"DATASET ERROR: {exc}")
        return 2

    split_warnings = assign_missing_splits(records, seed=args.seed)
    for warning in split_warnings:
        print(f"WARNING: {warning}")

    summary = validate_records(records)
    if not summary["valid"]:
        print("DATASET INVALID")
        for error in summary["errors"][:20]:
            print(f"  row {error.get('row')} [{error.get('field')}]: {error.get('message')}")
        return 2

    try:
        assert_no_split_leakage(records, train_split="train", eval_split="test")
        assert_no_split_leakage(records, train_split="train", eval_split="validation")
    except DatasetValidationError as exc:
        print(f"LEAKAGE ERROR: {exc}")
        return 2

    train_count = sum(1 for record in records if record.get("split") == "train")
    print(f"Dataset: {args.dataset}")
    print(f"Records: {len(records)} | train={train_count}")
    print(f"Split counts: {summary['split_counts']}")
    print(f"Label counts: {summary['label_counts']}")
    for warning in summary["warnings"][:10]:
        print(f"WARNING: {warning.get('message')}")

    names = sorted({str(record.get("source", "unknown")) for record in records})
    try:
        model = train_baseline(
            records,
            threshold=args.threshold,
            random_seed=args.seed,
            dataset_names=names,
            tune_on_validation=not args.no_tune_thresholds,
        )
    except ModelTrainingError as exc:
        print(f"TRAINING ERROR: {exc}")
        return 2

    save_model(model, args.model, args.metadata)
    metadata = model.metadata
    print("\nTrained model")
    print(f"  version: {metadata['version']}")
    print(f"  labels: {', '.join(metadata['labels'])}")
    print(f"  usable train records: {metadata['n_usable_train']}")
    print(f"  calibration: {metadata['calibration']}")
    print(
        "  thresholds: "
        + ", ".join(
            f"{label}={value:.2f}" for label, value in metadata["thresholds"].items()
        )
    )
    print(f"  demonstration mode: {metadata['demonstration_mode']}")
    print(f"  model: {args.model}")
    print(f"  metadata: {args.metadata}")
    if metadata["warnings"]:
        print("  warnings:")
        for warning in metadata["warnings"]:
            print(f"    - {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
