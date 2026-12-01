"""Annotation adjudication workflow."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.ml.labels import BIAS_LABELS


class AdjudicationError(ValueError):
    pass


def group_annotations_by_example(annotations: list[dict]) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = {}
    for ann in annotations:
        ex_id = ann["example_id"]
        groups.setdefault(ex_id, []).append(ann)
    return groups


def find_duplicate_submissions(annotations: list[dict]) -> list[dict]:
    """Detect duplicate submissions from same annotator for same example."""
    seen = set()
    dups = []
    for ann in annotations:
        key = (ann["example_id"], ann["annotator_id"])
        if key in seen:
            dups.append({"example_id": ann["example_id"], "annotator_id": ann["annotator_id"]})
        seen.add(key)
    return dups


def find_double_annotated(annotations: list[dict], min_annotators: int = 2) -> dict[str, list[dict]]:
    groups = group_annotations_by_example(annotations)
    out = {}
    for ex_id, anns in groups.items():
        unique_annotators = {a["annotator_id"] for a in anns}
        if len(unique_annotators) >= min_annotators:
            out[ex_id] = anns
    return out


def compute_disagreements(annotations: list[dict]) -> dict[str, Any]:
    """Compute disagreement report per label."""
    double = find_double_annotated(annotations, 2)
    report = {
        "double_annotated_examples": len(double),
        "total_examples": len(group_annotations_by_example(annotations)),
        "per_label": {},
    }
    for bl in BIAS_LABELS:
        agreements = 0
        total_pairs = 0
        disagreements_list = []
        for ex_id, anns in double.items():
            # Get all pairs
            for i in range(len(anns)):
                for j in range(i + 1, len(anns)):
                    a1, a2 = anns[i], anns[j]
                    v1 = a1["bias_labels"].get(bl)
                    v2 = a2["bias_labels"].get(bl)
                    if v1 is None or v2 is None:
                        continue
                    total_pairs += 1
                    if v1 == v2:
                        agreements += 1
                    else:
                        disagreements_list.append({
                            "example_id": ex_id,
                            "annotator_1": a1["annotator_id"],
                            "annotator_2": a2["annotator_id"],
                            "label": bl,
                            "value_1": v1,
                            "value_2": v2,
                        })
        report["per_label"][bl] = {
            "agreement_pairs": total_pairs,
            "agreements": agreements,
            "disagreements": total_pairs - agreements,
            "disagreement_rate": (total_pairs - agreements) / total_pairs if total_pairs else None,
            "examples_with_disagreement": len({d["example_id"] for d in disagreements_list}),
        }
    report["disagreement_details"] = []
    for ex_id, anns in double.items():
        for bl in BIAS_LABELS:
            vals = []
            for a in anns:
                v = a["bias_labels"].get(bl)
                if v is not None:
                    vals.append((a["annotator_id"], v))
            if len(set(v for _, v in vals)) > 1 and len(vals) >= 2:
                report["disagreement_details"].append({
                    "example_id": ex_id,
                    "label": bl,
                    "annotations": [{"annotator_id": aid, "value": v} for aid, v in vals],
                })
    return report


def create_adjudication(
    example_id: str,
    adjudicator_id: str,
    bias_labels: dict[str, bool],
    rationale: str,
    guideline_version: str,
    status: str = "adjudicated",
) -> dict:
    if status not in {"adjudicated", "needs_review", "rejected"}:
        raise AdjudicationError(f"Invalid status: {status}")
    if not all(bl in bias_labels for bl in BIAS_LABELS):
        raise AdjudicationError("Must provide all six bias labels")
    return {
        "example_id": example_id,
        "adjudicator_id": adjudicator_id,
        "bias_labels": bias_labels,
        "rationale": rationale,
        "guideline_version": guideline_version,
        "status": status,
        "adjudicated_at": datetime.now(timezone.utc).isoformat(),
    }


def load_adjudications(path: str | Path) -> dict[str, dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        if "adjudications" in data:
            data = data["adjudications"]
        else:
            # dict keyed by example_id
            out = {}
            for k, v in data.items():
                if isinstance(v, dict):
                    v["example_id"] = v.get("example_id") or k
                    out[v["example_id"]] = v
            return out
    out = {}
    for item in data:
        if isinstance(item, dict) and item.get("example_id"):
            out[item["example_id"]] = item
    return out


def save_adjudications(adjudications: dict[str, dict], path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps({"adjudications": list(adjudications.values())}, indent=2) + "\n", encoding="utf-8")
