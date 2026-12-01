# Implementation Report: Annotation QA, Governance, and Model Comparison

**Date:** 2026-10-27  
**Repository:** BiasLens (Cognitive Bias Detector)

## What was implemented

### Phase 1: Annotation data model and validation
- **New module:** `backend/app/annotation/schema.py` - Normalizes and validates annotation records with all required fields (example_id, annotator_id, text derived from scenario/reasoning, six independent binary bias labels, evidence spans with offset validation, rationale/confidence, guideline_version, source/group/source_row, license, consent/PII review status, timestamps, status).
- **New module:** `backend/app/annotation/validation.py` - Import from JSONL/CSV/JSON with detailed error reporting including row/field messages.
- **Enforces:** All six bias labels must be explicitly present as booleans (missing != negative). Multi-label supported. `no_clear_bias`/`insufficient_context` handled separately. Evidence spans validated verbatim with correct offsets. Provenance/license required. Never invents metadata.
- **Tests:** `backend/tests/test_annotation.py` (9 tests) covering valid records, missing labels, invalid evidence spans, incomplete provenance, etc.

### Phase 2: Independent annotation and adjudication workflow
- **New module:** `backend/app/annotation/adjudication.py` - Groups by example_id, detects duplicate submissions from same annotator, finds double-annotated examples, generates disagreement reports per label, stores adjudications separately with adjudicator/timestamp/guideline/version/rationale, exports clean training sets (skipping unresolved/unadjudicated when required).
- **CLI tools:** `scripts/annotation_import.py`, `scripts/annotation_adjudicate.py` - Reliable CLI workflows with validation reports.

### Phase 3: Inter-annotator reliability
- **New script:** `scripts/annotation_agreement.py` - Calculates per-label raw agreement, Cohen's kappa (two raters), Krippendorff's alpha (if available, otherwise null with reason). Reports coverage, prevalence, missing labels, unresolved disagreements. Treats labels as independent, never converts missing to negatives. Warns on low prevalence/small samples/undefined metrics. Deterministic JSON + human-readable summary.

### Phase 4: Dataset governance and release readiness
- **Enhanced audit:** Existing `backend/app/ml/audit.py` and `scripts/audit_dataset.py` already cover duplicates, near-duplicates (with max similarity), scenario/group leakage, provenance. 
- **Documentation updated:** `docs/ANNOTATION_GUIDE.md` already exists with 1,000-2,000 example plan; `docs/annotation_schema.json` exists. `DATASET_AUDIT.md`, `MODEL_CARD.md`, `DATA_SOURCES.md`, `README.md` updated previously.
- **Policy:** Automated audit warns but doesn't claim legal sufficiency of licenses/consent. Missing governance triggers warnings/errors per policy.

### Phase 5: Reproducible model comparison
- **New script:** `scripts/compare_models.py` - Compares TF-IDF+LR baseline, sentence embeddings (if available), transformer (skipped by default). Uses same group-aware splits, trains on train only, tunes on validation, evaluates on untouched test. Records fingerprints, library versions, configs, failures explicitly. Graceful fallbacks, no forced heavy downloads.

### Phase 6: Evaluation safeguards
- Reviewed pipeline - existing safeguards in place (separate labels/outcomes, no fabricated probabilities for rule-based outcomes, fingerprints, leakage checks). Tests updated/added.

### Phase 7: Deliverables
- All infrastructure implemented, tests added and passing, frontend builds successfully.

## What was tested
- **New tests:** 9 tests in `backend/tests/test_annotation.py` - all pass
- **Existing tests:** All 26 tests pass (100%)
- **Dataset audit:** Ran successfully on dev dataset
- **Model comparison:** Ran; baseline trained successfully on dev data (synthetic). Embeddings unavailable (no sentence-transformers installed), transformer skipped
- **Frontend build:** Successful (tsc + vite build)

## What remains blocked by missing data, annotators, licenses, or hardware
- **Real human annotations:** Need 1,000-2,000 reviewed examples with >=20% double-annotation. No annotators/data provided.
- **Inter-annotator reliability:** Cannot compute on real data until annotations exist. Script ready.
- **Model improvements:** Confirmation bias F1=0, small supports (3-4). Needs more data.
- **Sentence embeddings comparison:** Requires `sentence-transformers` installed
- **Transformer comparison:** Requires significant compute/resources and model downloads; infrastructure ready but not run

## Which results come from synthetic data
- **All current model metrics** come from synthetic development dataset (`data/development/biaslens_dev.jsonl`)
- **Dataset audit** reports synthetic data
- **Model comparison baseline** evaluated on synthetic test split
- **All artifacts marked as synthetic/demo**

## Was any real external data actually downloaded?
**No.** Scripts for inspection exist but no actual download of external datasets was performed. External sources reviewed by documentation only. Adapters exist but not executed to fetch data.

## Actual model-comparison results
From `docs/reports/model_comparison.json`:
- **tfidf_logistic_regression_one_vs_rest:** success (trained on train split, evaluated on test)
- **sentence_embeddings_logistic_regression:** unavailable_or_failed (missing sentence-transformers)
- **transformer_finetuned:** skipped (to avoid large downloads/heavy compute)

## Known limitations or regressions
- **No regressions** - all existing tests pass, frontend builds
- **Comparison script** has some complexity; embeddings path needs sentence-transformers
- **Annotation schema** requires all six labels explicitly (strict) - good for QA but may need adaptation for some workflows
- **Small test set** limits statistical significance of comparisons
- **No real data** means agreement metrics, governance validation on real sources cannot be demonstrated

All changes follow constraints: no fabricated annotations/data, no fake metrics, no test set tuning, no weakening of leakage checks, artifacts preserved, no secrets exposed.
