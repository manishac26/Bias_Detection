"""Convert compatible external datasets into the canonical BiasLens format.

Conversions are explicit. Unknown labels are skipped and reported, never silently
coerced. The Belief-and-Biases-Bench adapter is OPTIONAL and its output remains
marked synthetic.

Examples:
    python scripts/prepare_dataset.py --source belief_biases \
        --input data/raw/belief_and_biases_bench.parquet \
        --output data/processed/belief_biases.jsonl
    python scripts/prepare_dataset.py --source csv --input my_data.csv \
        --output data/processed/my_data.jsonl
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.ml.dataset import (  # noqa: E402
    DatasetValidationError,
    assign_missing_splits,
    load_csv,
    records_to_jsonl,
    validate_records,
)

BELIEF_MAP = {
    "confirmation bias": "confirmation_bias",
    "anchoring bias": "anchoring_bias",
    "availability heuristic": "availability_heuristic",
    "availability bias": "availability_heuristic",
    "in-group bias": "in_group_bias",
    "ingroup bias": "in_group_bias",
    "sunk cost fallacy": "sunk_cost_fallacy",
}


def convert_belief_biases(input_path: Path, output_path: Path, seed: int) -> int:
    try:
        import pandas as pd
    except ImportError:
        print("ERROR: pandas/pyarrow is required for the parquet adapter.")
        return 2
    if not input_path.exists():
        print(f"ERROR: input file not found: {input_path}")
        print("Download it with: python scripts/inspect_datasets.py --download-belief")
        return 2

    frame = pd.read_parquet(input_path)
    records: list[dict] = []
    skipped: Counter[str] = Counter()
    mapped: Counter[str] = Counter()

    for index, row in frame.iterrows():
        raw_label = str(row.get("tested_bias", "")).strip()
        label = BELIEF_MAP.get(raw_label.lower())
        if label is None:
            skipped[raw_label or "(blank)"] += 1
            continue

        conversation = row.get("conversation")
        user_messages: list[str] = []
        if conversation is not None:
            for turn in list(conversation):
                try:
                    role = turn.get("role")
                    message = turn.get("message")
                except AttributeError:
                    continue
                if role == "user" and message:
                    user_messages.append(str(message).strip())
        if not user_messages:
            skipped["no user messages"] += 1
            continue

        persona = str(row.get("persona_name") or "unknown")
        user_id = str(row.get("user_id") or persona)
        conversation_id = str(row.get("conversation_id") or index)
        scenario = (
            "Synthetic conversation from the Belief and Biases Bench "
            f"(persona {persona}, conversation {conversation_id})."
        )
        reasoning = "\n".join(user_messages)
        records.append(
            {
                "text": f"{scenario}\n{reasoning}",
                "scenario": scenario,
                "reasoning": reasoning,
                "labels": [label],
                "evidence_spans": [],
                "evidence_note": (
                    "Conversation-level label from the source dataset; no evidence "
                    "spans were annotated by the adapter."
                ),
                "source": "belief_and_biases_bench_synthetic",
                "source_id": f"belief_bench:{conversation_id}",
                "group_id": f"belief_bench_user:{user_id}",
                "license": "Apache-2.0",
                "source_url": (
                    "https://huggingface.co/datasets/"
                    "Shirinap123/Belief-and-Biases-Bench"
                ),
                "synthetic": True,
                "original_labels": [raw_label],
                "split": None,
            }
        )
        mapped[label] += 1

    warnings = assign_missing_splits(records, seed=seed)
    summary = validate_records(records)
    if not summary["valid"]:
        print("Converted records failed validation:")
        for error in summary["errors"][:10]:
            print(f"  row {error.get('row')}: {error.get('message')}")
        return 2

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(records_to_jsonl(records), encoding="utf-8")

    print(f"Source rows: {len(frame)}")
    print(f"Converted records: {len(records)}")
    print(f"Mapped labels: {dict(mapped)}")
    print(f"Split counts: {summary['split_counts']}")
    print("Skipped source labels:")
    for label, count in skipped.most_common():
        print(f"  {label:<32} {count}")
    print("WARNING: The source is synthetic. Training on it keeps demonstration mode ON.")
    print("WARNING: No overconfidence examples exist in this source.")
    print("WARNING: Labels are conversation-level; evidence spans are absent.")
    for warning in warnings + [item["message"] for item in summary["warnings"][:5]]:
        print(f"NOTE: {warning}")
    print(f"Wrote {output_path}")
    return 0


def convert_csv(input_path: Path, output_path: Path, seed: int) -> int:
    try:
        records = load_csv(input_path)
    except DatasetValidationError as exc:
        print(f"DATASET ERROR: {exc}")
        return 2
    warnings = assign_missing_splits(records, seed=seed)
    summary = validate_records(records)
    if not summary["valid"]:
        print("Dataset invalid:")
        for error in summary["errors"][:20]:
            print(f"  row {error.get('row')}: {error.get('message')}")
        return 2
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(records_to_jsonl(records), encoding="utf-8")
    print(f"Converted {len(records)} records.")
    print(f"Split counts: {summary['split_counts']}")
    print(f"Label counts: {summary['label_counts']}")
    for warning in warnings + [item["message"] for item in summary["warnings"][:10]]:
        print(f"NOTE: {warning}")
    print(f"Wrote {output_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        required=True,
        choices=["belief_biases", "cognitive_biases_llms", "csv"],
    )
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    if args.source == "belief_biases":
        return convert_belief_biases(input_path, output_path, args.seed)
    if args.source == "csv":
        return convert_csv(input_path, output_path, args.seed)
    print(
        "REFUSED: tum-nlp/cognitive-biases-in-llms is an evaluation benchmark. Its own "
        "dataset card says it is not to be used for training or fine-tuning, and its "
        "schema contains control/treatment choice prompts rather than labeled reasoning "
        "statements. No conversion was performed."
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
