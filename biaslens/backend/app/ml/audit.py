"""Reproducible dataset auditing without altering the source records."""

from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from typing import Iterable

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors

from app.ml.dataset import (
    SPLITS,
    _normalize_whitespace,
    dataset_fingerprint,
    record_group_key,
    validate_records,
)
from app.ml.labels import ALL_LABELS, BIAS_LABELS
from app.ml.text import analysis_text_from_record, word_count


def _normalized(value: object) -> str:
    return _normalize_whitespace(value)


def _duplicate_report(records: list[dict], field: str) -> dict:
    groups: dict[str, list[int]] = defaultdict(list)
    for index, record in enumerate(records, start=1):
        value = _normalized(record.get(field))
        if value:
            groups[value].append(index)

    duplicates = []
    for value, rows in groups.items():
        if len(rows) < 2:
            continue
        splits = {
            str(records[row - 1].get("split"))
            for row in rows
            if records[row - 1].get("split") in SPLITS
        }
        duplicates.append(
            {
                "value_preview": value[:180],
                "rows": rows,
                "count": len(rows),
                "splits": sorted(splits),
                "cross_split": len(splits) > 1,
            }
        )
    duplicates.sort(key=lambda item: (-item["count"], item["rows"][0]))
    return {
        "duplicate_groups": len(duplicates),
        "duplicate_records": sum(item["count"] - 1 for item in duplicates),
        "cross_split_groups": sum(1 for item in duplicates if item["cross_split"]),
        "groups": duplicates,
    }


def _length_summary(values: list[int]) -> dict:
    if not values:
        return {"count": 0, "min": 0, "median": 0.0, "mean": 0.0, "max": 0}
    return {
        "count": len(values),
        "min": min(values),
        "median": float(statistics.median(values)),
        "mean": float(statistics.mean(values)),
        "max": max(values),
    }


def _near_duplicates(
    records: list[dict],
    *,
    threshold: float,
    max_examples: int,
    top_pairs: int,
) -> tuple[list[dict], dict, list[str]]:
    empty_summary = {
        "pairs_searched": 0,
        "max_similarity": None,
        "max_cross_split_similarity": None,
        "max_pair": None,
    }
    if len(records) < 2:
        return [], empty_summary, []
    if len(records) > max_examples:
        return [], empty_summary, [
            f"Near-duplicate search skipped because {len(records)} records exceed "
            f"the configured limit of {max_examples}."
        ]

    texts = [analysis_text_from_record(record) for record in records]
    try:
        matrix = TfidfVectorizer(
            ngram_range=(1, 2),
            lowercase=True,
            sublinear_tf=True,
            min_df=1,
            stop_words="english",
        ).fit_transform(texts)
    except ValueError:
        return [], empty_summary, [
            "Near-duplicate search skipped: no usable tokens were found."
        ]

    neighbour_count = min(6, len(records))
    model = NearestNeighbors(
        n_neighbors=neighbour_count, metric="cosine", algorithm="brute"
    )
    model.fit(matrix)
    distances, indices = model.kneighbors(matrix)

    pairs: list[dict] = []
    seen: set[tuple[int, int]] = set()
    pairs_searched = 0
    max_similarity: float | None = None
    max_cross_split: float | None = None
    max_pair: dict | None = None

    for left in range(len(records)):
        for distance, right in zip(distances[left], indices[left]):
            right = int(right)
            if right <= left:
                continue
            key = (left, right)
            if key in seen:
                continue
            seen.add(key)
            left_text = _normalized(texts[left])
            right_text = _normalized(texts[right])
            if left_text == right_text:
                continue
            similarity = float(1.0 - distance)
            cross_split = records[left].get("split") != records[right].get("split")
            pairs_searched += 1
            summary = {
                "similarity": similarity,
                "a_row": left + 1,
                "b_row": right + 1,
                "a_split": records[left].get("split"),
                "b_split": records[right].get("split"),
                "a_labels": records[left].get("labels", []),
                "b_labels": records[right].get("labels", []),
                "a_preview": texts[left][:220],
                "b_preview": texts[right][:220],
                "cross_split": cross_split,
            }
            if max_similarity is None or similarity > max_similarity:
                max_similarity = similarity
                max_pair = summary
            if cross_split and (
                max_cross_split is None or similarity > max_cross_split
            ):
                max_cross_split = similarity
            if similarity < threshold:
                continue
            pairs.append(
                {
                    **summary,
                    "a_labels": records[left].get("labels", []),
                    "b_labels": records[right].get("labels", []),
                    "a_preview": texts[left][:220],
                    "b_preview": texts[right][:220],
                }
            )

    pairs.sort(key=lambda item: (-item["similarity"], item["a_row"], item["b_row"]))
    warnings = []
    cross_split_pairs = sum(1 for pair in pairs if pair["cross_split"])
    if cross_split_pairs:
        warnings.append(
            f"{cross_split_pairs} near-duplicate pair(s) cross split boundaries at "
            f"cosine >= {threshold:.2f}. Review them; similarity is not proof of "
            "leakage."
        )
    return (
        pairs[:top_pairs],
        {
            "pairs_searched": pairs_searched,
            "max_similarity": max_similarity,
            "max_cross_split_similarity": max_cross_split,
            "max_pair": max_pair,
        },
        warnings,
    )


def audit_records(
    records: Iterable[dict],
    *,
    near_duplicate_threshold: float = 0.90,
    max_near_duplicate_examples: int = 5000,
    top_near_duplicate_pairs: int = 100,
) -> dict:
    records = list(records)
    validation = validate_records(records)
    field_duplicates = {
        field: _duplicate_report(records, field)
        for field in ("text", "reasoning", "scenario")
    }
    near_duplicates, near_summary, near_warnings = _near_duplicates(
        records,
        threshold=near_duplicate_threshold,
        max_examples=max_near_duplicate_examples,
        top_pairs=top_near_duplicate_pairs,
    )

    label_stats = {}
    for label in ALL_LABELS:
        by_split = {
            split: sum(
                1
                for record in records
                if record.get("split") == split and label in record.get("labels", [])
            )
            for split in SPLITS
        }
        label_stats[label] = {
            "total": sum(by_split.values()),
            "by_split": by_split,
            "is_model_label": label in BIAS_LABELS,
            "is_outcome_label": label not in BIAS_LABELS,
        }

    scenario_counts = Counter(
        _normalized(record.get("scenario"))
        for record in records
        if _normalized(record.get("scenario"))
    )
    group_counts = Counter(
        record_group_key(record) for record in records if record_group_key(record)
    )
    source_counts = Counter(str(record.get("source") or "unknown") for record in records)
    license_counts = Counter(
        str(record.get("license") or "unspecified") for record in records
    )
    schema_fields = sorted({str(key) for record in records for key in record})
    reasoning_lengths = [
        word_count(str(record.get("reasoning") or "")) for record in records
    ]

    warnings = list(near_warnings)
    if not validation["provenance_counts"].get("license"):
        warnings.append(
            "No record carries a license field. Add explicit license/provenance "
            "metadata before mixing external data."
        )
    if not validation["provenance_counts"].get("source_id"):
        warnings.append(
            "No record carries a source_id. Stable source identifiers are needed for "
            "deduplication and annotation traceability."
        )
    if validation["cross_split_scenario_count"]:
        warnings.append(
            "Some scenarios cross split boundaries; inspect the reported leakage "
            "errors before training."
        )

    return {
        "fingerprint": dataset_fingerprint(records),
        "rows": len(records),
        "schema_fields": schema_fields,
        "validation": validation,
        "duplicates": field_duplicates,
        "near_duplicates": {
            "threshold": near_duplicate_threshold,
            **near_summary,
            "pairs": near_duplicates,
            "pair_count": len(near_duplicates),
            "cross_split_pair_count": sum(
                1 for pair in near_duplicates if pair["cross_split"]
            ),
        },
        "labels": label_stats,
        "scenarios": {
            "unique": len(scenario_counts),
            "max_records_per_scenario": max(scenario_counts.values(), default=0),
            "top_reused": [
                {"scenario": scenario[:180], "count": count}
                for scenario, count in scenario_counts.most_common(10)
                if count > 1
            ],
        },
        "groups": {
            "unique": len(group_counts),
            "max_records_per_group": max(group_counts.values(), default=0),
        },
        "sources": dict(source_counts),
        "licenses": dict(license_counts),
        "reasoning_word_counts": _length_summary(reasoning_lengths),
        "warnings": warnings,
    }


__all__ = ["audit_records"]
