"""Annotation schema and normalization for human annotation QA."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.ml.labels import BIAS_LABELS, OUTCOME_LABELS

BIAS_LABEL_SET = set(BIAS_LABELS)
OUTCOME_LABEL_SET = set(OUTCOME_LABELS)
ALL_KNOWN = BIAS_LABEL_SET | OUTCOME_LABEL_SET
GUIDELINE_VERSIONS = {"v1.0.0"}
ANNOTATOR_CONFIDENCE = {"low", "medium", "high"}
ANNOTATION_STATUS = {"draft", "independent", "adjudicated", "rejected", "needs_review"}
GOVERNANCE_STATUSES = {"unknown", "not_applicable", "reviewed", "approved", "blocked"}
CONSENT_STATUSES = {"unknown", "consented", "not_applicable", "rejected"}


class AnnotationValidationError(ValueError):
    """Raised when an annotation record is invalid."""


def _issue(row: int | None, field: str | None, message: str, severity: str = "error") -> dict:
    return {"row": row, "field": field, "message": message, "severity": severity}


def _require_string(value: Any, field: str, issues: list[dict], row: int | None) -> str | None:
    if value is None or str(value).strip() == "":
        issues.append(_issue(row, field, f"{field} is required."))
        return None
    return str(value).strip()


def _normalize_bool(value: Any) -> bool | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    key = str(value).strip().lower()
    if key in {"1", "true", "yes", "y"}:
        return True
    if key in {"0", "false", "no", "n"}:
        return False
    return None


def _normalize_timestamp(value: Any) -> str | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        if isinstance(value, datetime):
            dt = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).isoformat()
        raw = str(value).strip()
        # Try common formats
        for fmt in (
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S.%fZ",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%dT%H:%M:%S.%f%z",
            "%Y-%m-%d %H:%M:%S",
        ):
            try:
                dt = datetime.strptime(raw.replace("+00:00", "Z"), fmt) if fmt.endswith("Z") else datetime.strptime(raw, fmt)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.astimezone(timezone.utc).isoformat()
            except Exception:
                continue
        # Let pandas/dateutil-like parsing not be required; accept ISO-like strings
        if "T" in raw:
            return raw
        return raw
    except Exception:
        return None


def _derive_text(scenario: str, reasoning: str, text: str | None) -> str:
    if text and text.strip():
        return text.strip()
    combined = f"{scenario}\n{reasoning}".strip()
    if combined:
        return combined
    if reasoning.strip():
        return reasoning.strip()
    if scenario.strip():
        return scenario.strip()
    return ""


def normalize_annotation_record(row: dict[str, Any], row_index: int | None = None) -> tuple[dict | None, list[dict]]:
    """Normalize and validate a single annotation record.

    Returns (record, issues). Record is None if fatal errors are present.
    """
    issues: list[dict] = []
    lower = {str(k).strip().lower(): v for k, v in row.items()}
    # also check original keys for nested forms
    orig = row

    example_id = _require_string(
        lower.get("example_id") or lower.get("record_id") or lower.get("id") or lower.get("exampleid"),
        "example_id",
        issues,
        row_index,
    )
    annotator_id = _require_string(lower.get("annotator_id") or lower.get("annotator"), "annotator_id", issues, row_index)
    scenario = str(lower.get("scenario") or "").strip()
    reasoning = str(lower.get("reasoning") or "").strip()
    text_raw = lower.get("text")
    text = _derive_text(scenario, reasoning, str(text_raw).strip() if text_raw is not None and str(text_raw).strip() else None)
    if not text:
        issues.append(_issue(row_index, "text", "Unable to derive text from scenario/reasoning/text."))

    guideline_version = _require_string(
        lower.get("guideline_version") or lower.get("annotation_guideline_version") or lower.get("guidelines_version") or lower.get("guideline"),
        "guideline_version",
        issues,
        row_index,
    )
    if guideline_version and guideline_version not in GUIDELINE_VERSIONS:
        issues.append(_issue(row_index, "guideline_version", f"Unknown guideline_version: {guideline_version}. Supported: {sorted(GUIDELINE_VERSIONS)}"))

    source = _require_string(lower.get("source"), "source", issues, row_index)
    source_id = str(lower.get("source_id") or "").strip() or None
    group_id = str(lower.get("group_id") or lower.get("group") or "").strip() or None
    source_row = lower.get("source_row") or lower.get("sourcerow")
    license_name = _require_string(lower.get("license") or lower.get("licence"), "license", issues, row_index)

    # provenance governance
    consent_status = str(lower.get("consent_status") or lower.get("consent") or "unknown").strip().lower()
    if consent_status not in CONSENT_STATUSES:
        issues.append(_issue(row_index, "consent_status", f"Invalid consent_status: {consent_status}"))
    pii_review = str(lower.get("pii_review_status") or lower.get("pii_review") or lower.get("piireview") or "unknown").strip().lower()
    if pii_review not in GOVERNANCE_STATUSES:
        issues.append(_issue(row_index, "pii_review_status", f"Invalid pii_review_status: {pii_review}"))

    # labels - support multiple forms
    bias_labels_raw = lower.get("bias_labels") or lower.get("labels") or lower.get("model_labels") or lower.get("biases")
    bias_labels: dict[str, bool] = {}
    if isinstance(bias_labels_raw, dict):
        for k, v in bias_labels_raw.items():
            kl = str(k).strip().lower()
            # normalize
            from app.ml.labels import normalize_label
            norm = normalize_label(kl.replace(" ", "_")) if kl.replace(" ", "_") in __import__('app.ml.labels', fromlist=['BIAS_LABELS']).BIAS_LABELS or True else None
            # try direct
            if kl in BIAS_LABEL_SET or kl.replace(" ", "_") in BIAS_LABEL_SET:
                kl_norm = kl.replace(" ", "_") if kl.replace(" ", "_") in BIAS_LABEL_SET else kl
            else:
                kl_norm = kl
            if kl_norm in BIAS_LABEL_SET:
                bv = _normalize_bool(v)
                if bv is None:
                    issues.append(_issue(row_index, f"bias_labels.{kl_norm}", "Label value must be boolean."))
                else:
                    bias_labels[kl_norm] = bool(bv)
    elif isinstance(bias_labels_raw, (list, tuple)):
        issues.append(_issue(row_index, "bias_labels", "bias_labels must be an object mapping each of the six bias labels to boolean (missing != negative)."))
    elif bias_labels_raw is not None and str(bias_labels_raw).strip():
        issues.append(_issue(row_index, "bias_labels", "bias_labels must be an object mapping each of the six bias labels to boolean."))
    
    # Ensure all six present
    for bl in sorted(BIAS_LABEL_SET):
        if bl not in bias_labels:
            issues.append(_issue(row_index, f"bias_labels.{bl}", "Missing annotation for bias label (must be explicit true/false)."))
    
    # outcomes
    no_clear = _normalize_bool(lower.get("no_clear_bias") or lower.get("no_clear"))
    insufficient = _normalize_bool(lower.get("insufficient_context") or lower.get("insufficient"))
    if no_clear is None and ("no_clear_bias" in lower or "no_clear" in lower):
        # if key exists but not bool
        if lower.get("no_clear_bias") is not None or lower.get("no_clear") is not None:
            issues.append(_issue(row_index, "no_clear_bias", "Must be boolean."))
    if insufficient is None and ("insufficient_context" in lower or "insufficient" in lower):
        if lower.get("insufficient_context") is not None or lower.get("insufficient") is not None:
            issues.append(_issue(row_index, "insufficient_context", "Must be boolean."))
    
    # evidence spans
    evidence_spans = lower.get("evidence_spans") or lower.get("evidence") or lower.get("supporting_text") or []
    normalized_spans = []
    if evidence_spans:
        if isinstance(evidence_spans, list):
            for idx, span in enumerate(evidence_spans):
                if isinstance(span, dict):
                    q = str(span.get("quote") or span.get("text") or span.get("span") or "").strip()
                    fld = str(span.get("field") or "reasoning").strip()
                    try:
                        st = int(span.get("start", 0)) if span.get("start") is not None else 0
                        en = int(span.get("end", len(q))) if span.get("end") is not None else len(q)
                    except Exception:
                        issues.append(_issue(row_index, f"evidence_spans[{idx}]", "start/end must be integers."))
                        continue
                    if q and text and q not in text:
                        issues.append(_issue(row_index, f"evidence_spans[{idx}]", "Evidence span quote not found verbatim in text."))
                    if q and text:
                        if st < 0 or en > len(text) or st >= en:
                            issues.append(_issue(row_index, f"evidence_spans[{idx}]", "Invalid evidence span offsets."))
                        elif text[st:en] != q:
                            issues.append(_issue(row_index, f"evidence_spans[{idx}]", "Evidence span offsets do not match quote."))
                    normalized_spans.append({"field": fld, "quote": q, "start": st, "end": en, "rationale": str(span.get("rationale") or "").strip() or None})
                elif isinstance(span, str):
                    q = span.strip()
                    if q and text and q not in text:
                        issues.append(_issue(row_index, f"evidence_spans", "Evidence span quote not found verbatim in text."))
                    normalized_spans.append({"quote": q})
        else:
            issues.append(_issue(row_index, "evidence_spans", "evidence_spans must be a list."))
    
    rationale = str(lower.get("rationale") or lower.get("annotator_rationale") or lower.get("notes") or lower.get("explanation") or "").strip() or None
    confidence = str(lower.get("confidence") or lower.get("annotator_confidence") or lower.get("uncertainty") or "").strip().lower() or None
    if confidence and confidence not in ANNOTATOR_CONFIDENCE:
        issues.append(_issue(row_index, "confidence", f"Invalid confidence: {confidence}"))
    
    annotation_timestamp = _normalize_timestamp(lower.get("annotation_timestamp") or lower.get("timestamp") or lower.get("annotated_at") or lower.get("annotation_time"))
    annotation_status = str(lower.get("annotation_status") or "independent").strip().lower()
    if annotation_status not in ANNOTATION_STATUS:
        issues.append(_issue(row_index, "annotation_status", f"Invalid annotation_status: {annotation_status}"))
    
    if any(i["severity"] == "error" for i in issues):
        return None, issues
    
    record = {
        "example_id": example_id,
        "annotator_id": annotator_id,
        "scenario": scenario,
        "reasoning": reasoning,
        "text": text,
        "bias_labels": bias_labels,
        "no_clear_bias": no_clear,
        "insufficient_context": insufficient,
        "evidence_spans": normalized_spans,
        "rationale": rationale,
        "confidence": confidence,
        "guideline_version": guideline_version,
        "annotation_timestamp": annotation_timestamp,
        "annotation_status": annotation_status,
        "source": source,
        "source_id": source_id,
        "group_id": group_id,
        "source_row": int(source_row) if source_row is not None and str(source_row).strip() != "" else None,
        "license": license_name,
        "consent_status": consent_status,
        "pii_review_status": pii_review,
        "row_index": row_index,
    }
    return record, issues
