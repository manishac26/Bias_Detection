"""Calculate inter-annotator reliability for the six bias labels."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.annotation.adjudication import find_double_annotated, group_annotations_by_example  # noqa: E402
from app.annotation.validation import load_annotations  # noqa: E402
from app.ml.labels import BIAS_LABELS  # noqa: E402


def _cohens_kappa_two_raters(ratings1: list[int], ratings2: list[int]) -> float | None:
    if len(ratings1) != len(ratings2) or not ratings1:
        return None
    n = len(ratings1)
    # observed agreement
    po = sum(1 for a, b in zip(ratings1, ratings2) if a == b) / n
    # marginal probabilities
    p1_pos = sum(ratings1) / n
    p1_neg = 1 - p1_pos
    p2_pos = sum(ratings2) / n
    p2_neg = 1 - p2_pos
    pe = p1_pos * p2_pos + p1_neg * p2_neg
    if abs(1 - pe) < 1e-12:
        return None  # undefined
    kappa = (po - pe) / (1 - pe)
    return kappa


def _krippendorff_alpha_nominal_two(ratings1: list[int], ratings2: list[int]) -> float | None:
    # Simplified alpha for nominal, two coders - use standard formula
    try:
        import krippendorff  # type: ignore
        # krippendorff expects reliability_data as list of lists by coder
        data = [ratings1, ratings2]
        alpha = krippendorff.alpha(reliability_data=data, level_of_measurement="nominal")
        return float(alpha)
    except Exception:
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("annotations", help="Annotations JSONL/CSV/JSON")
    parser.add_argument("--output", help="Output JSON report")
    parser.add_argument("--summary", help="Output human-readable summary")
    args = parser.parse_args()

    records, issues = load_annotations(args.annotations)
    errors = [i for i in issues if i.get("severity") == "error"]
    if errors:
        print(f"ERROR: {len(errors)} validation errors in annotations", file=sys.stderr)
        for e in errors[:5]:
            print(f"  {e}", file=sys.stderr)
        return 2

    groups = group_annotations_by_example(records)
    double = find_double_annotated(records, 2)
    total_examples = len(groups)
    double_count = len(double)
    coverage = (double_count / total_examples) if total_examples else 0.0

    report = {
        "assumptions": [
            "Six labels treated as independent binary variables (not mutually exclusive).",
            "Missing labels are never treated as negatives.",
            "Only pairs of annotations are used for pairwise metrics where applicable.",
            "Low prevalence/small samples can make kappa/alpha unreliable or undefined.",
        ],
        "total_examples": total_examples,
        "double_annotated_examples": double_count,
        "overall_double_annotation_coverage": coverage,
        "per_label": {},
        "warnings": [],
        "missing_labels_count": 0,
        "unresolved_disagreements": 0,
    }

    for bl in BIAS_LABELS:
        r1_list = []
        r2_list = []
        pos1 = neg1 = pos2 = neg2 = 0
        pairs = 0
        for ex_id, anns in double.items():
            if len(anns) < 2:
                continue
            a1, a2 = anns[0], anns[1]  # use first pair for simplicity
            v1 = a1["bias_labels"].get(bl)
            v2 = a2["bias_labels"].get(bl)
            if v1 is None or v2 is None:
                report["missing_labels_count"] += 1
                continue
            r1_list.append(1 if v1 else 0)
            r2_list.append(1 if v2 else 0)
            if v1: pos1 += 1
            else: neg1 += 1
            if v2: pos2 += 1
            else: neg2 += 1
            pairs += 1
        if pairs == 0:
            report["per_label"][bl] = {
                "pairs": 0,
                "raw_agreement": None,
                "cohens_kappa": None,
                "krippendorff_alpha": None,
                "prevalence_annotator_1": None,
                "prevalence_annotator_2": None,
                "reason": "Insufficient double-annotated pairs with complete labels.",
            }
            report["warnings"].append(f"{bl}: no complete pairs available")
            continue
        raw_agreement = sum(1 for a,b in zip(r1_list,r2_list) if a==b) / pairs
        kappa = _cohens_kappa_two_raters(r1_list, r2_list)
        alpha = _krippendorff_alpha_nominal_two(r1_list, r2_list)
        if pairs < 10:
            report["warnings"].append(f"{bl}: only {pairs} pairs - statistics may be unreliable")
        if (pos1 + neg1) > 0 and pos1 / (pos1 + neg1) < 0.1 or (pos1 + neg1) > 0 and pos1 / (pos1 + neg1) > 0.9:
            report["warnings"].append(f"{bl}: low/high prevalence for annotator 1 - kappa may be unstable")
        report["per_label"][bl] = {
            "pairs": pairs,
            "raw_agreement": raw_agreement,
            "cohens_kappa": kappa,
            "krippendorff_alpha": alpha,
            "prevalence_annotator_1": pos1 / (pos1 + neg1) if (pos1 + neg1) else None,
            "prevalence_annotator_2": pos2 / (pos2 + neg2) if (pos2 + neg2) else None,
            "positive_count_annotator_1": pos1,
            "negative_count_annotator_1": neg1,
            "positive_count_annotator_2": pos2,
            "negative_count_annotator_2": neg2,
        }
        # count unresolved disagreements
        for a,b in zip(r1_list,r2_list):
            if a != b:
                report["unresolved_disagreements"] += 1

    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {args.output}")

    if args.summary:
        lines = []
        lines.append("=== Annotation Agreement Report ===")
        lines.append(f"Total examples: {total_examples}")
        lines.append(f"Double-annotated: {double_count} ({coverage:.1%})")
        lines.append(f"Missing labels: {report['missing_labels_count']}")
        lines.append(f"Unresolved disagreements (pairwise): {report['unresolved_disagreements']}")
        lines.append("")
        for bl in BIAS_LABELS:
            p = report["per_label"][bl]
            lines.append(f"{bl}: pairs={p.get('pairs')} raw={p.get('raw_agreement')} kappa={p.get('cohens_kappa')} alpha={p.get('krippendorff_alpha')}")
        if report["warnings"]:
            lines.append("")
            lines.append("Warnings:")
            for w in report["warnings"]:
                lines.append(f"  - {w}")
        Path(args.summary).parent.mkdir(parents=True, exist_ok=True)
        Path(args.summary).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Wrote {args.summary}")

    print(json.dumps({"double_annotated": double_count, "coverage": coverage}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
