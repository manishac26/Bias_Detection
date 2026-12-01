"""Dataset loading, normalization, validation, and leakage checks.

The canonical internal record is::

    {
      "text": str,
      "labels": [str, ...],
      "evidence_spans": [str, ...],
      "source": str,
      "split": "train" | "validation" | "test",
      # optional, used to map evidence back to the original fields:
      "scenario": str,
      "reasoning": str,
      "synthetic": bool,
      "original_labels": [...],
    }

External schemas are never silently converted: unknown labels are reported as
errors and preserved when an adapter explicitly maps them.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

from app.ml.labels import ALL_LABELS, MODEL_LABELS, normalize_label

SPLITS = ("train", "validation", "test")
_SPLIT_ALIASES = {
    "train": "train",
    "training": "train",
    "val": "validation",
    "valid": "validation",
    "validation": "validation",
    "dev": "validation",
    "test": "test",
    "testing": "test",
}
_LABEL_DELIMITERS = re.compile(r"\s*[|;]\s*")
_EVIDENCE_DELIMITERS = re.compile(r"\s*(?:\|\||\||;;)\s*")


class DatasetValidationError(ValueError):
    """Raised when a dataset cannot be used for training."""


def _split_label_string(value: str) -> list[str]:
    value = value.strip()
    if not value:
        return []
    if "|" in value or ";" in value:
        parts = _LABEL_DELIMITERS.split(value)
    else:
        parts = [part.strip() for part in value.split(",")]
    return [part for part in parts if part]


def normalize_labels(value: Any) -> tuple[list[str], list[str]]:
    """Return (normalized labels, unknown raw labels)."""
    if value is None:
        return [], []
    if isinstance(value, (list, tuple, set)):
        raw = [str(item) for item in value]
    else:
        raw = _split_label_string(str(value))

    labels: list[str] = []
    unknown: list[str] = []
    for item in raw:
        label = normalize_label(item)
        if label is None:
            unknown.append(item)
        elif label not in labels:
            labels.append(label)
    return labels, unknown


def normalize_evidence(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if str(item).strip()]
    raw = str(value)
    if "||" in raw or "|" in raw or ";;" in raw:
        parts = _EVIDENCE_DELIMITERS.split(raw)
    else:
        parts = raw.splitlines()
    return [part.strip() for part in parts if part.strip()]


def _parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in {"1", "true", "yes", "y", "synthetic"}


def normalize_split(value: Any) -> str | None:
    if value is None:
        return None
    key = str(value).strip().lower()
    if not key:
        return None
    return _SPLIT_ALIASES.get(key)


def _normalize_whitespace(value: Any) -> str:
    return " ".join(str(value or "").lower().split())


def record_group_key(record: dict) -> str:
    """Return the grouping key used to keep related examples in one split.

    An explicit ``group_id`` wins.  Otherwise records sharing a scenario are
    grouped together, with the full text as the final fallback.  Grouping by
    scenario prevents templated scenario families from crossing splits.
    """
    explicit = record.get("group_id")
    if explicit is not None and str(explicit).strip():
        return "group:" + str(explicit).strip()
    scenario = _normalize_whitespace(record.get("scenario"))
    if scenario:
        return "scenario:" + scenario
    text = _normalize_whitespace(record.get("text"))
    return "text:" + text if text else ""


def _stable_rank(key: str, seed: int) -> str:
    return hashlib.sha256(f"{seed}:{key}".encode("utf-8")).hexdigest()


def file_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def record_fingerprint(record: dict) -> str:
    payload = json.dumps(record, sort_keys=True, ensure_ascii=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def dataset_fingerprint(records: Iterable[dict]) -> str:
    """Order-independent fingerprint of canonical records."""
    hashes = sorted(record_fingerprint(record) for record in records)
    return hashlib.sha256("\n".join(hashes).encode("utf-8")).hexdigest()


def split_fingerprint(records: Iterable[dict], split: str) -> str:
    return dataset_fingerprint(
        record for record in records if record.get("split") == split
    )


def record_from_mapping(
    row: dict[str, Any], row_index: int | None = None, default_source: str = "user_upload"
) -> tuple[dict | None, list[dict]]:
    """Convert one raw mapping into the canonical record shape.

    Returns ``(record, issues)``.  The record is ``None`` when a fatal issue is
    found.  Issues are dicts with row/field/message/severity keys.
    """
    issues: list[dict] = []
    lower = {str(key).strip().lower(): value for key, value in row.items()}

    scenario = str(lower.get("scenario") or "").strip()
    reasoning = str(lower.get("reasoning") or "").strip()
    text = str(lower.get("text") or "").strip()
    if not text:
        text = f"{scenario}\n{reasoning}".strip()
    if not text:
        issues.append(
            _issue(row_index, "text", "A text value (or scenario/reasoning) is required.")
        )
        return None, issues

    group_id = str(
        lower.get("group_id")
        or lower.get("group")
        or lower.get("scenario_id")
        or lower.get("template_id")
        or ""
    ).strip()
    source_id = str(
        lower.get("source_id") or lower.get("record_id") or lower.get("id") or ""
    ).strip()
    license_name = str(lower.get("license") or lower.get("licence") or "").strip()
    source_url = str(lower.get("source_url") or lower.get("url") or "").strip()

    if not scenario and not reasoning:
        reasoning = text
        scenario = ""

    raw_labels = lower.get("labels", lower.get("label"))
    labels, unknown = normalize_labels(raw_labels)
    if unknown:
        issues.append(
            _issue(
                row_index,
                "labels",
                "Unknown label(s): " + ", ".join(sorted(set(unknown))),
            )
        )
    if not labels:
        issues.append(_issue(row_index, "labels", "At least one label is required."))

    if "insufficient_context" in labels and len(labels) > 1:
        issues.append(
            _issue(
                row_index,
                "labels",
                "insufficient_context cannot be combined with other labels.",
            )
        )
    if "no_clear_bias" in labels and len(labels) > 1:
        issues.append(
            _issue(
                row_index,
                "labels",
                "no_clear_bias is an outcome label and cannot be combined with "
                "bias labels.",
            )
        )

    split_raw = lower.get("split")
    split = normalize_split(split_raw)
    if split_raw not in (None, "") and split is None:
        issues.append(_issue(row_index, "split", f"Unknown split: {split_raw!r}"))

    source = str(lower.get("source") or default_source).strip() or default_source
    synthetic = _parse_bool(lower.get("synthetic")) or source.lower().startswith("synthetic")

    evidence = normalize_evidence(
        lower.get("evidence_spans", lower.get("evidence", lower.get("spans")))
    )
    evidence_issues = []
    for span in evidence:
        if span not in text:
            evidence_issues.append(span)
    if evidence_issues:
        issues.append(
            _issue(
                row_index,
                "evidence_spans",
                "Evidence span(s) not found verbatim in text: "
                + " | ".join(evidence_issues[:3]),
            )
        )

    original_labels = lower.get("original_labels", lower.get("original_label"))
    if isinstance(original_labels, str):
        original_labels = _split_label_string(original_labels)

    if any(issue["severity"] == "error" for issue in issues):
        return None, issues

    record = {
        "text": text,
        "scenario": scenario,
        "reasoning": reasoning,
        "labels": labels,
        "evidence_spans": evidence,
        "source": source,
        "split": split,
        "synthetic": synthetic,
    }
    if original_labels:
        record["original_labels"] = original_labels
    if group_id:
        record["group_id"] = group_id
    if source_id:
        record["source_id"] = source_id
    if license_name:
        record["license"] = license_name
    if source_url:
        record["source_url"] = source_url
    if row_index is not None:
        record["source_row"] = int(row_index)
    return record, issues


def _issue(
    row: int | None, field: str | None, message: str, severity: str = "error"
) -> dict:
    return {
        "row": row,
        "field": field,
        "message": message,
        "severity": severity,
    }


def load_jsonl(path: str | Path) -> list[dict]:
    records: list[dict] = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError as exc:
                raise DatasetValidationError(
                    f"Invalid JSON on line {line_number}: {exc.msg}"
                ) from exc
            record, issues = record_from_mapping(
                raw, row_index=line_number, default_source=Path(path).stem
            )
            errors = [issue for issue in issues if issue["severity"] == "error"]
            if errors:
                raise DatasetValidationError(errors[0]["message"])
            if record is not None:
                records.append(record)
    return records


def load_csv(path: str | Path) -> list[dict]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        return _load_csv_handle(handle, Path(path).stem)


def load_csv_bytes(content: bytes) -> list[dict]:
    text = content.decode("utf-8-sig", errors="replace")
    return _load_csv_handle(io.StringIO(text), "upload")


def _load_csv_handle(handle: Any, default_source: str) -> list[dict]:
    reader = csv.DictReader(handle)
    if not reader.fieldnames:
        raise DatasetValidationError("CSV file has no header row.")
    records: list[dict] = []
    for row_index, row in enumerate(reader, start=2):
        record, issues = record_from_mapping(
            dict(row), row_index=row_index, default_source=default_source
        )
        errors = [issue for issue in issues if issue["severity"] == "error"]
        if errors:
            raise DatasetValidationError(
                f"Row {row_index}: {errors[0]['message']}"
            )
        if record is not None:
            records.append(record)
    return records


def load_parquet(path: str | Path) -> list[dict]:
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise DatasetValidationError(
            "pandas/pyarrow is required to load parquet files."
        ) from exc
    frame = pd.read_parquet(path)
    records: list[dict] = []
    for index, row in frame.iterrows():
        record, issues = record_from_mapping(
            row.to_dict(), row_index=int(index) + 2, default_source=Path(path).stem
        )
        errors = [issue for issue in issues if issue["severity"] == "error"]
        if errors:
            raise DatasetValidationError(
                f"Row {index}: {errors[0]['message']}"
            )
        if record is not None:
            records.append(record)
    return records


def load_dataset(path: str | Path) -> list[dict]:
    suffix = Path(path).suffix.lower()
    if suffix in {".jsonl", ".ndjson"}:
        return load_jsonl(path)
    if suffix == ".csv":
        return load_csv(path)
    if suffix in {".parquet", ".pq"}:
        return load_parquet(path)
    if suffix == ".json":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(raw, dict) and "records" in raw:
            raw = raw["records"]
        if not isinstance(raw, list):
            raise DatasetValidationError("JSON dataset must be a list of records.")
        records: list[dict] = []
        for index, item in enumerate(raw, start=1):
            record, issues = record_from_mapping(
                item, row_index=index, default_source=Path(path).stem
            )
            errors = [issue for issue in issues if issue["severity"] == "error"]
            if errors:
                raise DatasetValidationError(f"Record {index}: {errors[0]['message']}")
            if record is not None:
                records.append(record)
        return records
    raise DatasetValidationError(
        f"Unsupported dataset extension {suffix!r}; use .jsonl, .csv, .json, or .parquet."
    )


def _split_targets(total: int) -> dict[str, int]:
    if total < 3:
        return {"train": total, "validation": 0, "test": 0}
    n_test = max(1, round(total * 0.15))
    n_val = max(1, round(total * 0.15))
    if n_test + n_val >= total:
        n_test = max(1, total - 2)
        n_val = min(1, total - n_test - 1)
    return {
        "train": total - n_test - n_val,
        "validation": n_val,
        "test": n_test,
    }


def assign_missing_splits(records: list[dict], seed: int = 42) -> list[str]:
    """Deterministically assign train/validation/test to records without a split.

    Related records are kept together using ``group_id``, scenario, or text as a
    grouping key.  The 70/15/15 allocation is seeded by a stable hash, and an
    attempt is made to place every model label in validation and test.  The
    function returns human-readable warnings; it does not silently break groups.
    """
    missing = [record for record in records if not record.get("split")]
    if not missing:
        return []

    warnings: list[str] = []
    existing_counts = Counter(
        record.get("split") for record in records if record.get("split") in SPLITS
    )
    targets = _split_targets(len(records))
    remaining = {
        split: max(0, targets[split] - existing_counts.get(split, 0))
        for split in SPLITS
    }

    missing_groups: dict[str, list[dict]] = defaultdict(list)
    for index, record in enumerate(missing):
        key = record_group_key(record) or f"row:{index}"
        missing_groups[key].append(record)

    explicit_group_splits: dict[str, set[str]] = defaultdict(set)
    for record in records:
        group_id = record.get("group_id")
        if group_id is not None and str(group_id).strip():
            explicit_group_splits[str(group_id).strip()].add(str(record.get("split")))

    unassigned: dict[str, list[dict]] = {}
    for key, group in missing_groups.items():
        explicit = key.removeprefix("group:")
        known_splits = explicit_group_splits.get(explicit, set()) & set(SPLITS)
        if known_splits:
            if len(known_splits) > 1:
                warnings.append(
                    f"Group {explicit!r} already spans multiple explicit splits; "
                    "the missing records were assigned to the first split and the "
                    "leakage check will report the conflict."
                )
            split = sorted(known_splits)[0]
            for record in group:
                record["split"] = split
            remaining[split] = max(0, remaining[split] - len(group))
        else:
            unassigned[key] = group

    def labels_in(split: str) -> set[str]:
        return {
            label
            for record in records
            if record.get("split") == split
            for label in record.get("labels", [])
            if label in MODEL_LABELS
        }

    label_frequency = Counter(
        label
        for group in unassigned.values()
        for record in group
        for label in set(record.get("labels", []))
        if label in MODEL_LABELS
    )

    for split in ("validation", "test"):
        if remaining[split] <= 0:
            continue
        needed = set(MODEL_LABELS) - labels_in(split)
        for label in sorted(needed, key=lambda item: (label_frequency[item], item)):
            candidates = [
                key
                for key, group in unassigned.items()
                if any(label in record.get("labels", []) for record in group)
            ]
            if not candidates:
                continue
            key = min(
                candidates,
                key=lambda item: (len(unassigned[item]), _stable_rank(item, seed)),
            )
            group = unassigned.pop(key)
            for record in group:
                record["split"] = split
            remaining[split] = max(0, remaining[split] - len(group))

    for key in sorted(
        unassigned, key=lambda item: (len(unassigned[item]), _stable_rank(item, seed))
    ):
        group = unassigned[key]
        candidates = [split for split in ("validation", "test") if remaining[split] > 0]
        if candidates:
            split = max(candidates, key=lambda item: (remaining[item], item == "test"))
        else:
            split = "train"
        for record in group:
            record["split"] = split
        remaining[split] = max(0, remaining[split] - len(group))

    warnings.insert(
        0,
        "Split column was missing; a deterministic group-aware 70/15/15 split "
        f"was assigned (seed={seed}). Groups use group_id, then scenario, then text.",
    )
    for split in ("validation", "test"):
        for label in MODEL_LABELS:
            if label not in labels_in(split):
                warnings.append(
                    f"Label {label} has no examples in the {split} split after "
                    "group-aware assignment."
                )
    return warnings


def validate_records(records: Iterable[dict]) -> dict:
    """Validate canonical records and return a summary suitable for the API."""
    records = list(records)
    errors: list[dict] = []
    warnings: list[dict] = []
    label_counts: Counter[str] = Counter()
    split_counts: Counter[str] = Counter()
    split_label_counts = {split: Counter() for split in SPLITS}
    labels_per_record: Counter[int] = Counter()
    text_to_splits: dict[str, set[str]] = defaultdict(set)
    text_to_rows: dict[str, list[int]] = defaultdict(list)
    scenario_to_splits: dict[str, set[str]] = defaultdict(set)
    scenario_to_rows: dict[str, list[int]] = defaultdict(list)
    group_to_splits: dict[str, set[str]] = defaultdict(set)
    group_to_rows: dict[str, list[int]] = defaultdict(list)
    source_counts: Counter[str] = Counter()
    provenance_counts: Counter[str] = Counter()
    insufficient_context_count = 0
    synthetic_count = 0

    for index, record in enumerate(records, start=1):
        text = str(record.get("text") or "").strip()
        if not text:
            errors.append(_issue(index, "text", "Empty text."))
            continue
        labels = record.get("labels") or []
        if not labels:
            errors.append(_issue(index, "labels", "No labels."))
        if len(labels) != len(set(labels)):
            errors.append(_issue(index, "labels", "Duplicate labels in one record."))
        if "insufficient_context" in labels and len(labels) > 1:
            errors.append(
                _issue(
                    index,
                    "labels",
                    "insufficient_context cannot be combined with other labels.",
                )
            )
        if "no_clear_bias" in labels and len(labels) > 1:
            errors.append(
                _issue(
                    index,
                    "labels",
                    "no_clear_bias is an outcome label and cannot be combined with "
                    "bias labels.",
                )
            )
        labels_per_record[len(labels)] += 1
        for label in labels:
            if label not in ALL_LABELS:
                errors.append(_issue(index, "labels", f"Unknown label: {label}"))
            else:
                label_counts[label] += 1
        split = record.get("split")
        if split not in SPLITS:
            warnings.append(
                _issue(index, "split", "Missing or unknown split.", severity="warning")
            )
        else:
            split_counts[split] += 1
            split_label_counts[split].update(
                label for label in labels if label in ALL_LABELS
            )

        for span in record.get("evidence_spans") or []:
            if span not in text:
                errors.append(
                    _issue(
                        index,
                        "evidence_spans",
                        f"Evidence span not found verbatim: {span[:80]!r}",
                    )
                )

        normalized = " ".join(text.lower().split())
        text_to_splits[normalized].add(str(split))
        text_to_rows[normalized].append(index)

        scenario = _normalize_whitespace(record.get("scenario"))
        if scenario:
            scenario_to_splits[scenario].add(str(split))
            scenario_to_rows[scenario].append(index)

        group_id = str(record.get("group_id") or "").strip()
        if group_id:
            group_to_splits[group_id].add(str(split))
            group_to_rows[group_id].append(index)

        source_counts[str(record.get("source") or "unknown")] += 1
        for field in ("source_id", "license", "source_url"):
            if str(record.get(field) or "").strip():
                provenance_counts[field] += 1
        if record.get("synthetic"):
            synthetic_count += 1

        if set(labels) == {"insufficient_context"}:
            insufficient_context_count += 1

    if insufficient_context_count:
        warnings.append(
            _issue(
                None,
                "labels",
                f"{insufficient_context_count} record(s) labeled insufficient_context "
                "are rule-based and excluded from supervised model training.",
                severity="warning",
            )
        )

    duplicates = [
        (text, rows, splits)
        for text, rows in text_to_rows.items()
        if len(rows) > 1
        for splits in [text_to_splits[text]]
    ]
    duplicate_count = sum(len(rows) - 1 for _, rows, _ in duplicates)
    for text, rows, splits in duplicates:
        real_splits = {split for split in splits if split in SPLITS}
        if len(real_splits) > 1:
            errors.append(
                _issue(
                    rows[0],
                    "text",
                    "Duplicate text appears in multiple splits "
                    f"({', '.join(sorted(real_splits))}); this is training/evaluation leakage.",
                )
            )
        else:
            warnings.append(
                _issue(
                    rows[0],
                    "text",
                    f"Duplicate text appears {len(rows)} times.",
                    severity="warning",
                )
            )

    duplicate_scenario_count = 0
    cross_split_scenario_count = 0
    for scenario, rows in scenario_to_rows.items():
        if len(rows) < 2:
            continue
        duplicate_scenario_count += len(rows) - 1
        real_splits = scenario_to_splits[scenario] & set(SPLITS)
        if len(real_splits) > 1:
            cross_split_scenario_count += 1
            errors.append(
                _issue(
                    rows[0],
                    "scenario",
                    "The same scenario appears in multiple splits "
                    f"({', '.join(sorted(real_splits))}); related examples can leak "
                    "across training and evaluation.",
                )
            )
        else:
            warnings.append(
                _issue(
                    rows[0],
                    "scenario",
                    f"The same scenario appears {len(rows)} times; verify that the "
                    "examples are not near-duplicates.",
                    severity="warning",
                )
            )

    cross_split_group_count = 0
    for group_id, rows in group_to_rows.items():
        real_splits = group_to_splits[group_id] & set(SPLITS)
        if len(real_splits) > 1:
            cross_split_group_count += 1
            errors.append(
                _issue(
                    rows[0],
                    "group_id",
                    f"Group {group_id!r} appears in multiple splits "
                    f"({', '.join(sorted(real_splits))}); this is group leakage.",
                )
            )

    model_label_counts = {label: label_counts.get(label, 0) for label in MODEL_LABELS}
    for label, count in model_label_counts.items():
        if count == 0:
            warnings.append(
                _issue(
                    None,
                    "labels",
                    f"Label {label} has no examples and will be excluded from training.",
                    severity="warning",
                )
            )
        else:
            train_count = split_label_counts["train"].get(label, 0)
            if train_count < 3:
                warnings.append(
                    _issue(
                        None,
                        "labels",
                        f"Label {label} has only {train_count} training example(s); "
                        "the model needs at least 3 to train that label.",
                        severity="warning",
                    )
                )
            for split in ("validation", "test"):
                if split_label_counts[split].get(label, 0) == 0:
                    warnings.append(
                        _issue(
                            None,
                            "labels",
                            f"Label {label} has no {split} examples; its "
                            f"{split} estimate is unavailable.",
                            severity="warning",
                        )
                    )

    preview = [
        {
            "text": (record.get("reasoning") or record.get("text") or "")[:240],
            "labels": record.get("labels") or [],
            "split": record.get("split"),
        }
        for record in records[:5]
    ]

    valid = not errors
    return {
        "valid": valid,
        "rows": len(records),
        "label_counts": dict(label_counts),
        "split_counts": dict(split_counts),
        "split_label_counts": {
            split: dict(split_label_counts[split]) for split in SPLITS
        },
        "labels_per_record": {
            str(count): frequency
            for count, frequency in sorted(labels_per_record.items())
        },
        "duplicate_count": duplicate_count,
        "duplicate_scenario_count": duplicate_scenario_count,
        "cross_split_scenario_count": cross_split_scenario_count,
        "cross_split_group_count": cross_split_group_count,
        "group_count": len(group_to_rows),
        "sources": dict(source_counts),
        "synthetic_fraction": (
            synthetic_count / len(records) if records else 0.0
        ),
        "provenance_counts": dict(provenance_counts),
        "errors": errors,
        "warnings": warnings,
        "preview": preview,
    }


def assert_no_split_leakage(
    records: Iterable[dict],
    *,
    train_split: str = "train",
    eval_split: str = "test",
) -> None:
    """Raise on exact text, scenario, or explicit-group leakage between splits.

    Near-duplicate detection is intentionally reported by the dataset audit
    tooling rather than enforced here, because a similarity threshold is a
    policy choice and should not be mistaken for proof of leakage.
    """
    records = list(records)

    def values(split: str, field: str) -> set[str]:
        result: set[str] = set()
        for record in records:
            if record.get("split") != split:
                continue
            if field == "text":
                value = _normalize_whitespace(record.get("text"))
            elif field == "scenario":
                value = _normalize_whitespace(record.get("scenario"))
            else:
                value = str(record.get("group_id") or "").strip().lower()
            if value:
                result.add(value)
        return result

    for field in ("text", "scenario", "group_id"):
        train = values(train_split, field)
        evaluation = values(eval_split, field)
        overlap = train & evaluation
        if overlap:
            raise DatasetValidationError(
                f"Training/evaluation leakage detected: {len(overlap)} identical "
                f"{field} value(s) occur in both {train_split!r} and {eval_split!r}."
            )


def split_records(records: Iterable[dict], split: str) -> list[dict]:
    return [record for record in records if record.get("split") == split]


def model_training_records(records: Iterable[dict]) -> list[dict]:
    """Records usable for supervised training.

    Bias labels are the positive targets.  ``no_clear_bias`` examples are kept
    with an empty label list so they act as all-negative examples.  Rule-based
    ``insufficient_context`` records and records with unrecognized labels are
    excluded.
    """
    result = []
    allowed = set(MODEL_LABELS) | {"no_clear_bias"}
    for record in records:
        raw_labels = record.get("labels") or []
        if not raw_labels or any(label not in allowed for label in raw_labels):
            continue
        if "insufficient_context" in raw_labels:
            continue
        copy = dict(record)
        copy["labels"] = [
            label for label in raw_labels if label in MODEL_LABELS
        ]
        result.append(copy)
    return result


def records_to_jsonl(records: Iterable[dict]) -> str:
    return "\n".join(json.dumps(record, ensure_ascii=True) for record in records) + "\n"


def dataset_is_synthetic(records: Iterable[dict]) -> bool:
    records = list(records)
    if not records:
        return True
    return all(
        record.get("synthetic") or str(record.get("source", "")).lower().startswith("synthetic")
        for record in records
    )
