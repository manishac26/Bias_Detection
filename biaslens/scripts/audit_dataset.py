"""Audit a canonical BiasLens dataset and write a machine-readable report.

Run from the project root:

    python scripts/audit_dataset.py
    python scripts/audit_dataset.py --dataset data/processed/my_data.jsonl \
        --output data/processed/my_data_audit.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.ml.audit import audit_records  # noqa: E402
from app.ml.dataset import (  # noqa: E402
    DatasetValidationError,
    file_sha256,
    load_dataset,
)


def display_path(value: str) -> str:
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
    parser.add_argument(
        "--output",
        default=str(PROJECT_ROOT / "data" / "development" / "biaslens_dev_audit.json"),
    )
    parser.add_argument("--near-duplicate-threshold", type=float, default=0.90)
    parser.add_argument("--max-near-duplicate-examples", type=int, default=5000)
    parser.add_argument("--top-near-duplicate-pairs", type=int, default=100)
    args = parser.parse_args()

    try:
        records = load_dataset(args.dataset)
    except DatasetValidationError as exc:
        print(f"DATASET ERROR: {exc}")
        return 2

    report = audit_records(
        records,
        near_duplicate_threshold=args.near_duplicate_threshold,
        max_near_duplicate_examples=args.max_near_duplicate_examples,
        top_near_duplicate_pairs=args.top_near_duplicate_pairs,
    )
    report["dataset"] = display_path(args.dataset)
    report["dataset_sha256"] = file_sha256(args.dataset)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    validation = report["validation"]
    print(f"Dataset: {report['dataset']}")
    print(f"Rows: {report['rows']} | fingerprint: {report['fingerprint'][:16]}...")
    print(f"Split counts: {validation['split_counts']}")
    print(f"Label counts: {validation['label_counts']}")
    print(f"Valid: {validation['valid']}")
    print(
        "Duplicates: "
        f"text={report['duplicates']['text']['duplicate_records']} | "
        f"reasoning={report['duplicates']['reasoning']['duplicate_records']} | "
        f"scenario={report['duplicates']['scenario']['duplicate_records']}"
    )
    print(
        "Cross-split scenarios: "
        f"{validation['cross_split_scenario_count']} | cross-split groups: "
        f"{validation['cross_split_group_count']}"
    )
    print(
        "Near-duplicate pairs "
        f"(cosine >= {args.near_duplicate_threshold:.2f}): "
        f"{report['near_duplicates']['pair_count']} | cross-split: "
        f"{report['near_duplicates']['cross_split_pair_count']}"
    )
    maximum = report["near_duplicates"]["max_similarity"]
    cross_maximum = report["near_duplicates"]["max_cross_split_similarity"]
    print(
        "Max cosine similarity: "
        f"{maximum:.3f}" if maximum is not None else "Max cosine similarity: n/a"
    )
    print(
        "Max cross-split cosine: "
        f"{cross_maximum:.3f}"
        if cross_maximum is not None
        else "Max cross-split cosine: n/a"
    )
    if report["warnings"]:
        print("Warnings:")
        for warning in report["warnings"]:
            print(f"  - {warning}")
    if validation["errors"]:
        print("Validation errors:")
        for error in validation["errors"][:20]:
            print(f"  - row {error.get('row')} [{error.get('field')}]: {error.get('message')}")
    print(f"Wrote {output}")
    return 0 if validation["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
