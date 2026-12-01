"""Evaluate the trained model on a genuine held-out split.

Run from the project root:

    python scripts/evaluate_model.py
    python scripts/evaluate_model.py --dataset data/processed/eval.jsonl --split test
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.ml.dataset import (  # noqa: E402
    DatasetValidationError,
    assert_no_split_leakage,
    dataset_fingerprint,
    file_sha256,
    load_dataset,
    split_fingerprint,
    validate_records,
)
from app.ml.evaluation import (  # noqa: E402
    EvaluationError,
    evaluate_model,
    summarize_for_console,
)
from app.ml.model_store import load_model  # noqa: E402


def display_path(value: str) -> str:
    """Use a portable project-relative path in the evaluation report when possible."""
    path = Path(value)
    try:
        return path.resolve().relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return str(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        default=str(PROJECT_ROOT / "data" / "development" / "biaslens_dev.jsonl"),
    )
    parser.add_argument("--split", default="test")
    parser.add_argument(
        "--model", default=str(PROJECT_ROOT / "models" / "biaslens_baseline.joblib")
    )
    parser.add_argument(
        "--output", default=str(PROJECT_ROOT / "models" / "evaluation.json")
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="Override every label threshold. Not recommended; fixed thresholds are "
        "recorded in model metadata.",
    )
    args = parser.parse_args()

    model = load_model(args.model)
    if model is None:
        print(f"MODEL ERROR: no model found at {args.model}. Run scripts/train_model.py.")
        return 2

    try:
        records = load_dataset(args.dataset)
    except DatasetValidationError as exc:
        print(f"DATASET ERROR: {exc}")
        return 2

    summary = validate_records(records)
    if not summary["valid"]:
        print("DATASET INVALID")
        for error in summary["errors"][:20]:
            print(f"  row {error.get('row')}: {error.get('message')}")
        return 2

    try:
        assert_no_split_leakage(records, train_split="train", eval_split=args.split)
    except DatasetValidationError as exc:
        print(f"LEAKAGE ERROR: {exc}")
        return 2

    synthetic = all(
        record.get("synthetic")
        or str(record.get("source", "")).lower().startswith("synthetic")
        for record in records
        if record.get("split") == args.split
    )
    if synthetic:
        print(
            "NOTICE: this evaluation split is synthetic/illustrative. The metrics are "
            "a pipeline check, NOT real-world model performance."
        )

    try:
        result = evaluate_model(
            model,
            records,
            split=args.split,
            dataset_name=display_path(args.dataset),
            synthetic=synthetic,
            threshold_override=args.threshold,
        )
    except EvaluationError as exc:
        print(f"EVALUATION ERROR: {exc}")
        return 2

    if args.threshold is not None:
        result["warnings"].append(
            f"Threshold override {args.threshold} was supplied on the command line."
        )

    result["dataset_sha256"] = file_sha256(args.dataset)
    result["records_sha256"] = dataset_fingerprint(records)
    result["split_sha256"] = split_fingerprint(records, args.split)
    result["model_artifact_sha256"] = file_sha256(args.model)
    result["model_training_dataset_fingerprint"] = model.metadata.get(
        "dataset_fingerprint"
    )
    if result["model_training_dataset_fingerprint"] != result["records_sha256"]:
        result["warnings"].append(
            "The evaluation dataset fingerprint does not match the dataset "
            "fingerprint recorded at training time. This is expected for a genuinely "
            "external evaluation set, but the difference must be documented."
        )

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(summarize_for_console(result))
    print(f"\nWrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
