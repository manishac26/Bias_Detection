"""Import and validate annotation files."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.annotation.validation import load_annotations  # noqa: E402
from app.annotation.adjudication import find_duplicate_submissions, find_double_annotated  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Path to annotations JSONL/CSV/JSON")
    parser.add_argument("--output", help="Output normalized JSONL")
    parser.add_argument("--report", help="Output validation report JSON")
    args = parser.parse_args()

    try:
        records, issues = load_annotations(args.input)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    errors = [i for i in issues if i.get("severity") == "error"]
    warnings = [i for i in issues if i.get("severity") == "warning"]

    dups = find_duplicate_submissions(records)
    double = find_double_annotated(records, 2)

    report = {
        "input": args.input,
        "total_records": len(records),
        "errors": len(errors),
        "warnings": len(warnings),
        "issues": issues,
        "duplicate_submissions": dups,
        "double_annotated_examples": len(double),
        "double_annotated_coverage": (len(double) / len(set(r["example_id"] for r in records))) if records else 0.0,
    }

    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote report {args.report}")

    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        with Path(args.output).open("w", encoding="utf-8") as f:
            for rec in records:
                f.write(json.dumps(rec, ensure_ascii=True) + "\n")
        print(f"Wrote {args.output}")

    print(f"Records: {len(records)} | Errors: {len(errors)} | Warnings: {len(warnings)} | Double-annotated: {len(double)}")
    if errors:
        for e in errors[:10]:
            print(f"  ERROR row={e.get('row')} {e.get('field')}: {e.get('message')}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
