# BiasLens Dataset Audit

**Audit date:** 2026-10-27  
**Dataset:** `data/development/biaslens_dev.jsonl`  
**Rows:** 128  
**Dataset SHA-256:** `b593d687d6638346bdfa17e978836303b1d30d3646cb56bfd03c255954178122`  
**Records fingerprint:** `f89de2d7fb61a57f61d5d671c16d6645207e0b8c525658c63d3a3653713097f0`  
**Report:** `data/development/biaslens_dev_audit.json`

## Executive summary

The current dataset is internally valid for pipeline verification, with no exact
text/reasoning duplicates, no cross-split scenario leakage, and no cross-split
group leakage. It is still a **small synthetic development set**, not a
real-world benchmark. The largest scientific risks are low per-label support,
the absence of real human annotation, all `insufficient_context` examples being
placed in test, and weak confirmation-bias performance.

The audit also exposed implementation defects that were corrected:

- threshold selection used the full text while training/evaluation used the
  reasoning-only field;
- split assignment was described as deterministic but used a random shuffle;
- leakage checks ignored shared scenarios and explicit groups;
- `no_clear_bias` was treated as a trained class and received fabricated
  probabilities;
- provenance and reproducibility metadata were incomplete;
- there was no executable dataset-audit workflow.

## 1. Methodology

The audit was run with:

```powershell
python scripts/audit_dataset.py
```

Checks performed:

1. Canonical loading and schema validation.
2. Split counts and label support by split.
3. Exact duplicate groups for `text`, `reasoning`, and `scenario`, after
   whitespace normalization.
4. Cross-split scenario leakage and explicit `group_id` leakage.
5. Provenance coverage for `source_id`, `license`, `group_id`, and `source`.
6. TF-IDF word unigram/bigram cosine similarity with English stop words and
   sublinear term frequency.
7. Nearest-neighbour search (`k=6`, brute-force cosine) and reporting of pairs
   at or above `0.90`; the maximum overall and maximum cross-split similarity
   are recorded even when below threshold.
8. Deterministic fingerprints for the full dataset and each split.

Near-duplicate similarity is a review signal, not proof of leakage. Exact text,
scenario, and group checks are hard validation errors.

## 2. Composition

| Split | Records | Notes |
| --- | ---: | --- |
| Train | 72 | 10 `no_clear_bias` all-negative examples included |
| Validation | 22 | 18 model-evaluable; 4 `no_clear_bias` |
| Test | 34 | 18 bias + 4 `no_clear_bias`; 12 `insufficient_context` excluded from model metrics |
| Total | 128 | 116 model-evaluable across train/validation/test |

### Label support

| Label | Train | Validation | Test | Total | Role |
| --- | ---: | ---: | ---: | ---: | --- |
| `confirmation_bias` | 13 | 3 | 3 | 19 | Model label |
| `anchoring_bias` | 11 | 3 | 3 | 17 | Model label |
| `availability_heuristic` | 10 | 3 | 4 | 17 | Model label |
| `overconfidence_bias` | 10 | 5 | 4 | 19 | Model label |
| `in_group_bias` | 11 | 3 | 3 | 17 | Model label |
| `sunk_cost_fallacy` | 11 | 3 | 3 | 17 | Model label |
| `no_clear_bias` | 10 | 4 | 4 | 18 | Outcome / all-negative training |
| `insufficient_context` | 0 | 0 | 12 | 12 | Rule-based outcome |

Multi-label combinations exist, including two-label bias records. Every
per-label test support is 3-4 examples, so per-label metrics are descriptive
only.

### Provenance

| Field | Coverage |
| --- | ---: |
| `source` | 128 / 128 |
| `source_id` | 128 / 128 |
| `group_id` | 128 / 128 |
| `license` | 128 / 128 |
| `annotation_status` | 128 / 128 |
| Loader `source_row` | 128 / 128 |

All records are marked synthetic and repository-generated. No external training
data is used.

## 3. Duplicate and leakage findings

| Check | Result |
| --- | --- |
| Exact duplicate text groups | 0 |
| Exact duplicate reasoning groups | 0 |
| Duplicate scenario groups | 1 |
| Duplicate scenario records | 1 (two rows sharing one scenario) |
| Cross-split scenario groups | 0 |
| Cross-split explicit groups | 0 |
| Near-duplicate pairs at cosine >= 0.90 | 0 |
| Near-duplicate cross-split pairs at cosine >= 0.90 | 0 |
| Maximum cosine similarity | 0.528 |
| Maximum cross-split cosine similarity | 0.528 |

The one duplicate scenario is `"forecasting product adoption."` at rows 19 and
49. Both records are in the test split, so this is not train/evaluation leakage.
It remains a data-quality issue for future expansion and should be merged or
differentiated before a larger release.

The maximum near-duplicate pair is row 53 (train, `overconfidence_bias`) versus
row 119 (test, `insufficient_context`), cosine `0.528`. The texts are:

- train: "The decision is obvious, and anyone who disagrees is simply mistaken."
- test: "The decision seems obvious."

This is a short-phrase overlap across different lengths and labels, not a
near-duplicate. It is below the audit threshold and does not require exclusion,
but it illustrates why short examples need extra review in future annotation.

## 4. Audit-justified implementation changes

| Issue found | Change |
| --- | --- |
| Threshold tuning used `record["text"]`; training/evaluation used reasoning only | Added `analysis_text_from_record` and routed training, tuning, evaluation, and prediction through the same field policy |
| `assign_missing_splits` claimed deterministic hashing but used `random.shuffle` | Replaced with seeded SHA-256 ranking and group-aware assignment |
| Leakage checks covered only exact text | Added cross-split scenario and explicit `group_id` checks |
| `no_clear_bias` was a seventh trained class and could receive a fabricated probability | Removed it from model labels; retained its records as all-negative examples; rule-derived outcomes now return `null` scores |
| `insufficient_context` and `no_clear_bias` looked like probabilistic predictions | API now returns `raw_score=null`, `probability=null`, `confidence=null`, and a "derived outcome" explanation |
| Provenance was incomplete | Added `source_id`, `group_id`, `license`, `source_url`, `source_row`, and fingerprint fields |
| Evaluation could silently use stale data or a mismatched artifact | Added dataset, split, model-artifact, and training-dataset fingerprints plus mismatch warnings |
| No repeatable audit existed | Added `backend/app/ml/audit.py` and `scripts/audit_dataset.py` |
| Belief-and-Biases adapter did not preserve user grouping | Adapter now sets `group_id` from `user_id` so related conversations stay in one split |

These changes improve reproducibility and claim discipline. They do not turn the
synthetic data into real-world evidence.

## 5. Current model and evaluation after the audit

**Model version:** `biaslens-tfidf-lr-20261027T065400Z-74d0f9e2`  
**Trained model labels:** six bias patterns  
**Outcome labels:** `no_clear_bias`, `insufficient_context`  
**Threshold:** `0.40` globally, selected on validation  
**Test examples:** 22 model-evaluable (18 bias-positive, 4 `no_clear_bias`)

| Metric | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| Macro | 0.556 | 0.569 | 0.495 |
| Micro | 0.579 | 0.550 | 0.564 |
| Outcome | 0.867 | 0.722 | 0.788 |

Outcome accuracy is `0.682` with confusion counts TP 13, FP 2, FN 5, TN 2.
Evidence overlap is `1.000` on 11 checked predictions.

Warnings carried in `models/evaluation.json`:

- all evaluation examples are synthetic or illustrative;
- only 22 examples are available;
- 12 `insufficient_context` examples are excluded;
- every per-label test support is below five;
- outcome metrics are rule-derived, not calibrated probabilities;
- thresholds were selected on validation, not test.

## 6. External data review

| Source | Status | Reason |
| --- | --- | --- |
| `tum-nlp/cognitive-biases-in-llms` | Excluded from training | Evaluation-only dataset card; control/treatment prompt schema; no evidence spans for this task |
| `Shirinap123/Belief-and-Biases-Bench` | Optional adapter only | Synthetic conversations, Apache-2.0; no overconfidence class; conversation-level labels; no gold spans |
| `cognitive-biases.github.io/data/` | Reference only | 220 concepts, 43 evidence reviews, 11 decision contexts, 15 comparisons; CC BY-NC-SA 4.0; not training data |
| C-Journal / ACL 2024 | Excluded | 14 cognitive distortions, not the same construct as the six biases; no verified direct dataset download/licence workflow found on the paper page |

External data remains governed by its own terms. Do not train on a source whose
card prohibits training. Do not redistribute non-commercial or share-alike
content without review.

## 7. Plan for 1,000-2,000 examples

The current set remains a pipeline fixture. The target dataset should contain:

| Segment | Minimum |
| --- | ---: |
| Each of six bias labels | 200 |
| `no_clear_bias` | 200 |
| `insufficient_context` | 150 |
| Hard negatives | 200 |
| Source/style diversity | 300 |

Requirements:

- At least 20% double annotation, with per-label kappa/alpha reported.
- Third-annotator adjudication for disagreements.
- Exact evidence spans with verified offsets.
- Group-aware splitting by template, user, conversation, or scenario family.
- Explicit provenance and licence for every record.
- No LLM output accepted as ground truth without independent human review.
- No protected-characteristic inference and no diagnosis language.

Full instructions and the machine-readable schema are in
[`docs/ANNOTATION_GUIDE.md`](docs/ANNOTATION_GUIDE.md) and
[`docs/annotation_schema.json`](docs/annotation_schema.json).

## 8. Remaining risks

- **Synthetic only:** no real-world validity claim is possible.
- **Tiny test set:** 22 evaluable examples and 3-4 supports per model label.
- **Confirmation bias:** 0 F1; the model does not reliably detect it.
- **Outcome imbalance:** only four `no_clear_bias` examples in test.
- **Rule-based test placement:** all 12 `insufficient_context` examples are in
  test; this is acceptable for a rule check but not a representative split.
- **No human annotation study:** inter-annotator agreement has not been measured.
- **No demographic or subgroup evaluation:** fairness claims are unsupported.
- **Short-text ambiguity:** the maximum near-duplicate pair shows how terse
  texts can look similar while carrying different labels.
- **Model iteration:** the test split has been used during development history;
  it is a pipeline check, not a pristine leaderboard.

## 9. Acceptance checklist

- [x] Dataset validates against the canonical schema.
- [x] Exact text and reasoning duplicates are zero.
- [x] No scenario or explicit group crosses split boundaries.
- [x] Provenance fields are complete for the development set.
- [x] Model labels and outcome labels are separated.
- [x] Rule-derived outcomes no longer expose fabricated probabilities.
- [x] Evaluation records dataset, split, and artifact fingerprints.
- [x] Audit script is reproducible and documented.
- [ ] At least 1,000 human-reviewed examples collected.
- [ ] Double-annotation reliability measured.
- [ ] Real-world distribution and subgroup behavior evaluated.
