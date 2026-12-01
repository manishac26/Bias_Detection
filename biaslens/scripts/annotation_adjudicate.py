"""Create or merge adjudications."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.annotation.adjudication import create_adjudication, load_adjudications, save_adjudications  # noqa: E402
from app.ml.labels import BIAS_LABELS  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adjudications", required=True, help="Existing adjudications JSON")
    parser.add_argument("--example-id", required=True)
    parser.add_argument("--adjudicator-id", required=True)
    parser.add_argument("--guideline-version", required=True)
    parser.add_argument("--rationale", required=True)
    parser.add_argument("--status", default="adjudicated", choices=["adjudicated", "needs_review", "rejected"])
    parser.add_argument("--labels", required=True, help="Comma-separated list of true labels from the six biases")
    args = parser.parse_args()

    adj = load_adjudications(args.adjudications)
    true_labels = set(x.strip() for x in args.labels.split(",") if x.strip())
    bias_labels = {bl: bl in true_labels for bl in BIAS_LABELS}
    try:
        entry = create_adjudication(args.example_id, args.adjudicator_id, bias_labels, args.rationale, args.guideline_version, args.status)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    adj[entry["example_id"]] = entry
    save_adjudications(adj, args.adjudications)
    print(f"Saved adjudication for {entry['example_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
