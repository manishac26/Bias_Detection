"""Safe dataset upload parsing and validation."""

from __future__ import annotations

import csv
import io
import json
import re
import uuid
from collections import Counter
from pathlib import Path

from app.core.config import Settings
from app.ml.dataset import (
    DatasetValidationError,
    assign_missing_splits,
    records_to_jsonl,
    record_from_mapping,
    validate_records,
)

_TOKEN_RE = re.compile(r"^[a-f0-9]{32}$")
_SUPPORTED_EXTENSIONS = {".csv", ".jsonl", ".ndjson", ".json", ".parquet"}


class DatasetService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.upload_dir = Path(settings.upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def _parse_rows(
        self, filename: str, content: bytes
    ) -> tuple[list[dict], list[dict], list[str], list[str]]:
        suffix = Path(filename).suffix.lower()
        records: list[dict] = []
        issues: list[dict] = []
        warnings: list[str] = []
        columns: list[str] = []

        if suffix not in _SUPPORTED_EXTENSIONS:
            issues.append(
                {
                    "row": None,
                    "field": None,
                    "message": (
                        "Unsupported file type. Use .csv, .jsonl, .json, or .parquet."
                    ),
                    "severity": "error",
                }
            )
            return records, issues, warnings, columns

        if suffix in {".jsonl", ".ndjson"}:
            text = content.decode("utf-8-sig", errors="replace")
            for line_number, line in enumerate(text.splitlines(), start=1):
                if not line.strip():
                    continue
                try:
                    raw = json.loads(line)
                except json.JSONDecodeError as exc:
                    issues.append(
                        {
                            "row": line_number,
                            "field": None,
                            "message": f"Invalid JSON: {exc.msg}",
                            "severity": "error",
                        }
                    )
                    continue
                if not isinstance(raw, dict):
                    issues.append(
                        {
                            "row": line_number,
                            "field": None,
                            "message": "Each JSONL line must be an object.",
                            "severity": "error",
                        }
                    )
                    continue
                columns.extend(str(key) for key in raw.keys())
                record, row_issues = record_from_mapping(
                    raw, row_index=line_number, default_source=Path(filename).stem
                )
                issues.extend(row_issues)
                if record is not None:
                    records.append(record)

        elif suffix == ".json":
            try:
                parsed = json.loads(content.decode("utf-8-sig", errors="replace"))
            except json.JSONDecodeError as exc:
                issues.append(
                    {
                        "row": None,
                        "field": None,
                        "message": f"Invalid JSON: {exc.msg}",
                        "severity": "error",
                    }
                )
                return records, issues, warnings, columns
            if isinstance(parsed, dict) and "records" in parsed:
                parsed = parsed["records"]
            if not isinstance(parsed, list):
                issues.append(
                    {
                        "row": None,
                        "field": None,
                        "message": "JSON dataset must be a list of records.",
                        "severity": "error",
                    }
                )
                return records, issues, warnings, columns
            for index, raw in enumerate(parsed, start=1):
                if not isinstance(raw, dict):
                    issues.append(
                        {
                            "row": index,
                            "field": None,
                            "message": "Each record must be an object.",
                            "severity": "error",
                        }
                    )
                    continue
                columns.extend(str(key) for key in raw.keys())
                record, row_issues = record_from_mapping(
                    raw, row_index=index, default_source=Path(filename).stem
                )
                issues.extend(row_issues)
                if record is not None:
                    records.append(record)

        elif suffix == ".parquet":
            try:
                import pandas as pd
            except ImportError:
                issues.append(
                    {
                        "row": None,
                        "field": None,
                        "message": "Parquet support requires pandas/pyarrow.",
                        "severity": "error",
                    }
                )
                return records, issues, warnings, columns
            try:
                frame = pd.read_parquet(io.BytesIO(content))
            except Exception as exc:  # noqa: BLE001 - parser errors vary
                issues.append(
                    {
                        "row": None,
                        "field": None,
                        "message": f"Could not read parquet file: {type(exc).__name__}",
                        "severity": "error",
                    }
                )
                return records, issues, warnings, columns
            columns = [str(column) for column in frame.columns]
            for index, row in frame.iterrows():
                record, row_issues = record_from_mapping(
                    row.to_dict(), row_index=int(index) + 2, default_source=Path(filename).stem
                )
                issues.extend(row_issues)
                if record is not None:
                    records.append(record)

        else:  # CSV
            text = content.decode("utf-8-sig", errors="replace")
            reader = csv.DictReader(io.StringIO(text))
            if not reader.fieldnames:
                issues.append(
                    {
                        "row": None,
                        "field": None,
                        "message": "CSV file has no header row.",
                        "severity": "error",
                    }
                )
                return records, issues, warnings, columns
            columns = [str(column) for column in reader.fieldnames]
            lower_columns = {str(column).strip().lower() for column in reader.fieldnames}
            if "labels" not in lower_columns and "label" not in lower_columns:
                issues.append(
                    {
                        "row": None,
                        "field": "labels",
                        "message": "A 'labels' (or 'label') column is required.",
                        "severity": "error",
                    }
                )
            if (
                "text" not in lower_columns
                and not {"scenario", "reasoning"} & lower_columns
            ):
                issues.append(
                    {
                        "row": None,
                        "field": "text",
                        "message": "Provide a 'text' column or 'scenario'/'reasoning' columns.",
                        "severity": "error",
                    }
                )
            for row_number, row in enumerate(reader, start=2):
                record, row_issues = record_from_mapping(
                    dict(row), row_index=row_number, default_source=Path(filename).stem
                )
                issues.extend(row_issues)
                if record is not None:
                    records.append(record)

        columns = sorted({column for column in columns if column})
        return records, issues, warnings, columns

    def validate_upload(self, filename: str, content: bytes) -> dict:
        if len(content) > self.settings.max_dataset_bytes:
            return {
                "valid": False,
                "filename": Path(filename).name,
                "rows": 0,
                "columns": [],
                "label_counts": {},
                "split_counts": {},
                "duplicate_count": 0,
                "errors": [
                    {
                        "row": None,
                        "field": None,
                        "message": (
                            f"File exceeds the {self.settings.max_dataset_mb} MB limit."
                        ),
                        "severity": "error",
                    }
                ],
                "warnings": [],
                "preview": [],
                "upload_token": None,
                "message": "Upload rejected: file too large.",
            }

        if not content:
            return {
                "valid": False,
                "filename": Path(filename).name,
                "rows": 0,
                "columns": [],
                "label_counts": {},
                "split_counts": {},
                "duplicate_count": 0,
                "errors": [
                    {
                        "row": None,
                        "field": None,
                        "message": "File is empty.",
                        "severity": "error",
                    }
                ],
                "warnings": [],
                "preview": [],
                "upload_token": None,
                "message": "Upload rejected: empty file.",
            }

        try:
            records, raw_issues, parse_warnings, columns = self._parse_rows(
                filename, content
            )
        except DatasetValidationError as exc:
            records, raw_issues, parse_warnings, columns = [], [], [str(exc)], []

        errors = [issue for issue in raw_issues if issue["severity"] == "error"]
        warnings = [issue for issue in raw_issues if issue["severity"] == "warning"]

        split_warnings = assign_missing_splits(records, seed=self.settings.random_seed)
        for message in parse_warnings + split_warnings:
            warnings.append(
                {
                    "row": None,
                    "field": None,
                    "message": message,
                    "severity": "warning",
                }
            )

        summary = validate_records(records)
        errors.extend(summary["errors"])
        warnings.extend(summary["warnings"])

        label_counts = summary["label_counts"]
        split_counts = summary["split_counts"]
        duplicate_count = summary["duplicate_count"]
        preview = summary["preview"]

        valid = not errors and bool(records)
        upload_token = None
        if valid:
            upload_token = uuid.uuid4().hex
            path = self.upload_dir / f"{upload_token}.jsonl"
            path.write_text(records_to_jsonl(records), encoding="utf-8")

        message = (
            f"Dataset is valid: {len(records)} record(s)."
            if valid
            else f"Dataset has {len(errors)} error(s); no training token was issued."
        )
        if not records and not errors:
            message = "No records were found in the file."

        return {
            "valid": valid,
            "filename": Path(filename).name,
            "rows": len(records),
            "columns": columns,
            "label_counts": label_counts,
            "split_counts": split_counts,
            "duplicate_count": duplicate_count,
            "errors": errors,
            "warnings": warnings,
            "preview": preview,
            "upload_token": upload_token,
            "message": message,
        }

    def load_upload(self, token: str) -> list[dict]:
        if not _TOKEN_RE.match(token):
            raise DatasetValidationError("Invalid upload token.")
        path = (self.upload_dir / f"{token}.jsonl").resolve()
        if self.upload_dir.resolve() not in path.parents:
            raise DatasetValidationError("Invalid upload path.")
        if not path.exists():
            raise DatasetValidationError("Upload token not found or expired.")
        from app.ml.dataset import load_jsonl

        return load_jsonl(path)

    def development_records(self) -> list[dict]:
        from app.ml.dataset import load_jsonl

        path = Path(self.settings.development_dataset_path)
        if not path.exists():
            raise DatasetValidationError(
                "The development dataset is missing. Run scripts/generate_dev_dataset.py."
            )
        return load_jsonl(path)

    def summarize(self, records: list[dict]) -> dict:
        label_counts = Counter(
            label for record in records for label in record.get("labels", [])
        )
        split_counts = Counter(record.get("split") for record in records)
        return {
            "label_counts": dict(label_counts),
            "split_counts": {str(key): value for key, value in split_counts.items()},
        }
