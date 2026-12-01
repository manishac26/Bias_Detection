# Model Card: BiasLens TF-IDF Logistic-Regression Demonstrator

## Model summary

| Field | Value |
| --- | --- |
| Model version | `biaslens-tfidf-lr-20261027T065400Z-74d0f9e2` |
| Trained at | 2026-10-27T06:54:00Z |
| Evaluated at | 2026-10-27T06:54:10Z |
| Model type | `tfidf_logistic_regression_one_vs_rest` |
| Task | Multi-label text-pattern classification |
| Input | Decision scenario + written reasoning; classification uses reasoning text |
| Output | Per-label probability, calibrated confidence where available, threshold decision, evidence spans, explanation |
| Model labels | Six bias patterns |
| Outcome labels | `no_clear_bias`, `insufficient_context` |
| Language | English |
| Training data | 72 synthetic training examples (including all-negative examples) |
| Demonstration mode | On |
| Calibration | Sigmoid (Platt) via `CalibratedClassifierCV`, 3-fold CV on the training split |
| Decision threshold | Single global `0.40`, selected on validation |
| Dataset fingerprint | `f89de2d7fb61a57f...` |

BiasLens is a local-first prototype for prompting reflection about written
decision reasoning. It detects patterns associated with six cognitive biases and
then reports one of three application outcomes: `bias_detected`,
`no_clear_bias`, or `insufficient_context`. It is not a psychological test and
does not measure a person's character, intent, or mental health.

## Architecture

1. **Features:** TF-IDF over word unigrams and bigrams; English stop words;
   sublinear term frequency; `min_df=1`.
2. **Classifier:** one-vs-rest logistic regression with a separate decision
   boundary for each of the six bias labels.
3. **Negative examples:** `no_clear_bias` records carry an empty label set
   during training, so every bias classifier sees balanced negative examples.
   They are not trained as a seventh class.
4. **Calibration:** Platt sigmoid calibration fitted with three-fold
   cross-validation on the training split. If calibration cannot be fitted, the
   service reports scores as uncalibrated instead of pretending they are
   probabilities.
5. **Thresholds:** a single global threshold is chosen from
   `[0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60]` by validation macro F1. A global
   threshold is used because the validation split is very small. The test split
   is not used to select the threshold.
6. **Evidence:** positive TF-IDF x coefficient terms are mapped back to source
   sentences. This is a localization aid based on model association, not causal
   explanation.
7. **Insufficient context:** a deterministic rule flags reasoning shorter than
   40 characters or fewer than 8 words. It is not learned and is excluded from
   supervised training and model evaluation.
8. **No clear bias:** when no bias probability passes its threshold, the API
   reports `no_clear_bias` without inventing a probability for that outcome.
   `raw_score`, `probability`, and `confidence` are `null` for rule-derived
   outcome labels.

### Labels

Trained model labels:

- `confirmation_bias`
- `anchoring_bias`
- `availability_heuristic`
- `overconfidence_bias`
- `in_group_bias`
- `sunk_cost_fallacy`

Outcome labels:

- `no_clear_bias`: enough context, but no bias passed threshold.
- `insufficient_context`: rule-based abstention.

`no_clear_bias` and `insufficient_context` are not trained categories.

## Training data

Source: `data/development/biaslens_dev.jsonl`  
Manifest: `data/development/MANIFEST.json`  
Version: synthetic `synthetic_biaslens_dev_v1`  
Licence: synthetic content created for this repository; no external data copied.

- 128 total records: 72 train, 22 validation, 34 test.
- Hand-authored, illustrative English examples with multi-label annotations and
  approximate synthetic evidence spans.
- 18 `no_clear_bias` records supply all-negative training examples.
- 12 `insufficient_context` records sit in the test split and are excluded from
  model metrics, leaving 22 evaluated examples (18 positive, 4 `no_clear_bias`).
- Every record carries `source_id`, `group_id`, `license`,
  `annotation_status`, and a loader-added `source_row`.
- Splitting is deterministic and group-aware. Exact text, scenario, and explicit
  group leakage are blocking validation errors.
- No external dataset is used for the headline model.
- The `tum-nlp/cognitive-biases-in-llms` benchmark is excluded as
  evaluation-only; Belief-and-Biases-Bench is an optional synthetic adapter and
  is not used for reported metrics.

See [DATA_SOURCES.md](DATA_SOURCES.md) for provenance and exclusion decisions,
and [DATASET_AUDIT.md](DATASET_AUDIT.md) for the current audit.

## Evaluation

Evaluation file: `models/evaluation.json`  
Split: `test`  
Synthetic: **yes**  
Model-evaluable examples: **22** (`insufficient_context` excluded)  
Threshold: **0.40** for every model label  
Dataset fingerprint: `f89de2d7fb61a57f61d5d671c16d6645207e0b8c525658c63d3a3653713097f0`  
Test split fingerprint: `da4738351467e429f1240dbe8ae34dba00da6bf3a6aa459e4aa1b30552894b11`

### Aggregate results

| Metric | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| Macro | 0.556 | 0.569 | **0.495** |
| Micro | 0.579 | 0.550 | **0.564** |

Macro treats every label equally, including weak labels. Micro treats every
label-example decision equally and is dominated by the more frequent labels.

### Application outcome

The binary outcome treats any gold bias label as `bias_detected` and
`no_clear_bias` as negative. Predictions use the same rule.

| Outcome metric | Value |
| --- | ---: |
| Precision | 0.867 |
| Recall | 0.722 |
| F1 | 0.788 |
| Accuracy | 0.682 |
| Confusion | TP 13, FP 2, FN 5, TN 2 |

This outcome metric is descriptive. It is not a calibrated probability and is
not comparable to clinical or psychological assessments.

### Per-label results

| Label | Precision | Recall | F1 | Support | Predicted |
| --- | ---: | ---: | ---: | ---: | ---: |
| Confirmation bias | 0.000 | 0.000 | 0.000 | 3 | 0 |
| Anchoring bias | 0.500 | 1.000 | 0.667 | 3 | 6 |
| Availability heuristic | 1.000 | 0.250 | 0.400 | 4 | 1 |
| Overconfidence bias | 0.667 | 0.500 | 0.571 | 4 | 3 |
| In-group bias | 0.500 | 1.000 | 0.667 | 3 | 6 |
| Sunk-cost fallacy | 0.667 | 0.667 | 0.667 | 3 | 3 |

### Evidence localization

- Overlap with gold synthetic spans: **1.000**
- Examples checked: **11**
- This checks approximate span overlap only. It is not a measure of explanation
  quality, faithfulness, or causal validity.

### How to read these numbers

These metrics are a **pipeline check**, not an estimate of real-world accuracy.
The test set is tiny and synthetic, and every per-label support is below five.
Confirmation bias currently has zero F1, so the model is not reliable for that
category. The model was iterated during development, so the test split should
also be treated as a development-time check rather than a pristine benchmark.
No claim of generalization is made.

## Intended use

- Educational demonstrations of explainable multi-label text classification.
- Personal reflection on a written decision rationale.
- UX and ML engineering reference for evidence highlighting, calibration
  reporting, provenance tracking, and local-first analysis.
- Research prototyping with clearly synthetic or appropriately governed data.

## Out-of-scope use

Do **not** use BiasLens to:

- diagnose, screen, profile, or rank people;
- make or support employment, lending, housing, insurance, education, health,
  immigration, legal, or disciplinary decisions;
- infer protected characteristics or proxy for them;
- surveil communications or monitor individuals;
- justify punishment, exclusion, or differential treatment;
- present synthetic metrics as evidence of real-world validity.

A high score is a prompt for review. A low score is not proof of objectivity.

## Limitations and risks

- **Small synthetic data:** 72 training examples and 22 model-evaluable test
  examples.
- **Weak labels:** confirmation bias scores 0 F1; availability recall is 0.25.
- **Unstable estimates:** per-label support is only 3-4 examples.
- **Outcome dominance:** most evaluable test records contain a bias, so outcome
  accuracy is sensitive to the small negative group.
- **Text-only:** the model cannot see outcomes, incentives, history, context,
  tone, or evidence that was not written down.
- **Language and style:** English stop-word preprocessing and training data may
  disadvantage dialect, brevity, translation, neurodivergent writing, or
  domain-specific language.
- **No demographic evaluation:** fairness across groups cannot be established
  from this dataset.
- **Calibration limits:** Platt scaling on very little data may still be
  overconfident; uncalibrated fallback is labeled explicitly.
- **Evidence is associative:** highlighted terms influence the model, but that
  does not prove a causal reason for the decision.
- **False positives and false negatives:** both can harm trust. The app should
  never be the sole basis for a consequential judgment.
- **Distribution shift:** real decision texts will differ from the synthetic
  examples.
- **Rule-based gates:** the 40-character/8-word rule can miss terse but
  meaningful input or accept long but vague input.
- **Optional LLM explanations:** if enabled, text is sent to the configured
  provider; generation can introduce errors. The classification remains local
  and `llm_used` is reported.

## Ethical considerations

BiasLens should support reflection and better human review, not automate
judgment about people. Users should be told when a result is machine-generated,
given a way to contest it, and protected from having a probabilistic text signal
treated as fact. The interface avoids diagnostic language and exposes
limitations, thresholds, demonstration status, and evidence uncertainty.

Do not collect sensitive text without consent. Do not use the tool to infer
protected characteristics. Keep human accountability for any decision.

## Reproducing the model

From the project root:

```powershell
python scripts/audit_dataset.py
python scripts/train_model.py
python scripts/evaluate_model.py
python -m pytest
```

Useful options:

```powershell
python scripts/train_model.py --no-tune-thresholds
python scripts/train_model.py --dataset data/processed/my_data.jsonl
python scripts/evaluate_model.py --split validation
```

The shipped artifact was trained with scikit-learn `1.5.2`, NumPy `1.26.4`,
and joblib `1.4.2`. `requirements.txt` constrains those major/minor versions so
Docker and local environments load the pickle consistently. Retraining with a
different dependency version can change probabilities; regenerate the artifact
and evaluation in the same environment you deploy.

Retraining creates a new model version and makes existing evaluation results
stale. Re-run evaluation and review the new report before citing metrics. The
model page reports when the evaluation file does not match the loaded model.
The evaluation file records the dataset, split, model-artifact, and training
dataset fingerprints so stale or mismatched reports can be detected.

## Versioning

The version string combines the model family, UTC training timestamp, and a
configuration hash. If thresholds, data, or features change, the version changes.
Do not compare metrics across versions without checking the corresponding
metadata and evaluation files.
