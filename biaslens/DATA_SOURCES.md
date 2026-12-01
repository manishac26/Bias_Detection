# Data Sources and Provenance

BiasLens separates **demonstration training data**, **reference material**, and
**external benchmarks that were reviewed but not used**. This document records
what was verified, what was excluded, and why.

## 1. Headline development dataset (used)

**File:** `data/development/biaslens_dev.jsonl`  
**Manifest:** `data/development/MANIFEST.json`  
**Source:** `synthetic_biaslens_dev_v1`  
**Licence:** synthetic content created for this repository; no external data
copied.

| Attribute | Value |
| --- | --- |
| Records | 128 |
| Train | 72 |
| Validation | 22 |
| Test | 34 |
| Task | Multi-label bias-pattern classification |
| Language | English |
| Nature | Hand-authored, illustrative, synthetic |

### Label distribution

| Label | Train | Validation | Test |
| --- | ---: | ---: | ---: |
| `confirmation_bias` | 13 | 3 | 3 |
| `anchoring_bias` | 11 | 3 | 3 |
| `availability_heuristic` | 10 | 3 | 4 |
| `overconfidence_bias` | 10 | 5 | 4 |
| `in_group_bias` | 11 | 3 | 3 |
| `sunk_cost_fallacy` | 11 | 3 | 3 |
| `no_clear_bias` | 10 | 4 | 4 |
| `insufficient_context` | 0 | 0 | 12 |

Label totals can exceed the record count because some examples carry multiple
labels. The six bias labels are the only trained model labels. `no_clear_bias`
is an outcome label whose records supply all-negative training examples.
`insufficient_context` is a deterministic rule-based outcome; it is excluded
from training and from the 22-example model evaluation.

### What each record contains

- `text`, `scenario`, and `reasoning`
- one or more canonical `labels`
- optional synthetic `evidence_spans`
- `source`, `synthetic`, and `split`
- `source_id`, `group_id`, `license`, and `annotation_status`
- a loader-added `source_row` for traceability
- an `evidence_note` where spans are approximate or absent

The dataset fingerprint is
`f89de2d7fb61a57f61d5d671c16d6645207e0b8c525658c63d3a3653713097f0`.
Run `python scripts/audit_dataset.py` to regenerate the full audit. See
[`DATASET_AUDIT.md`](DATASET_AUDIT.md) for current duplicate, scenario, group,
near-duplicate, and provenance findings.

### Intended use and limits

The dataset exists to verify the full pipeline: validation, leakage checks,
splitting, training, calibration, threshold selection, evaluation, evidence
localization, API behavior, and UI presentation. It is **not** a representative
sample of real decision-makers. It does not support claims about base rates,
demographics, workplaces, or real-world accuracy. Every evaluation response and
the model page label these metrics as synthetic.

## 2. `tum-nlp/cognitive-biases-in-llms` (reviewed, excluded)

- Dataset: <https://huggingface.co/datasets/tum-nlp/cognitive-biases-in-llms>
- HF API verified: license `cc-by-sa-4.0`, tags indicate English/CSV.
- Metadata inspected with `scripts/inspect_datasets.py`.
- The dataset card describes an **evaluation benchmark** and states that the data
  should not be used for training or fine-tuning.
- Its schema is built around control/treatment choice prompts rather than
  labeled free-text decision reasoning with evidence spans.
- **Decision:** excluded from training and from headline evaluation. The adapter
  CLI explicitly refuses this source. No files downloaded.

## 3. Belief-and-Biases-Bench (optional adapter, not headline data)

- Dataset: <https://huggingface.co/datasets/Shirinap123/Belief-and-Biases-Bench>
- HF API verified: license `apache-2.0`.
- Contents: approximately 2,500 **synthetic** GPT-4o-mini conversations.
- Licence reported on the dataset card: Apache-2.0.
- Coverage: confirmation, anchoring, availability, in-group, and sunk-cost
  patterns. It has **no overconfidence examples**.
- Labels are conversation-level; there are no gold evidence spans.
- Schema includes `conversation`, `tested_bias`, `persona_name`, and related
  metadata.
- **No files downloaded.** Adapter exists for inspection only; not used for headline training.

The optional adapter lives in `scripts/prepare_dataset.py`. It maps only
explicitly recognized labels and skips unknown labels with a report. Output stays
marked `synthetic: true` and keeps demonstration mode on. It records
`source_id`, `group_id` (derived from `user_id`), `license` (Apache-2.0), and
`source_url` so related conversations cannot cross split boundaries.

```powershell
python scripts/inspect_datasets.py --download-belief
python scripts/prepare_dataset.py --source belief_biases `
  --input data/raw/belief_and_biases_bench.parquet `
  --output data/processed/belief_biases.jsonl
```

**Decision:** useful for optional coverage experiments, but not used for the
headline model or metrics because it is synthetic, lacks one target class, has
no evidence annotations, and has a different label granularity.

## 4. Cognitive Biases Knowledge Dataset (reference only)

- Dataset: <https://cognitive-biases.github.io/data/>
- Published concept library: 220 entries.
- Licence: CC BY-NC-SA 4.0.
- Entries have mixed review status; some are marked `generated` and have not
  necessarily been reviewed.
- **Decision:** used only to cross-check coverage and terminology. BiasLens
  definitions, patterns, examples, questions, and recommendations are original
  summaries written for this repository. The external text is not copied into
  the app.

## 5. C-Journal cognitive-distortion dataset (reviewed, excluded)

- Paper: <https://aclanthology.org/2024.lrec-main.286/>
- Described as 34,370 crowd-sourced, questionnaire, and re-purposed journal
  entries covering **14 cognitive distortions**.
- Cognitive distortions are not equivalent to the six cognitive biases used here.
- A public reuse licence and a verified direct download workflow were not
  confirmed during this build.
- **Decision:** excluded. Mapping distortions to biases would require a
  defensible label crosswalk and separate validation.

## 6. Knowledge library

`backend/app/knowledge/biases.json` contains eight entries: six detectable
biases, `no_clear_bias`, and `insufficient_context`. Each entry includes an
original definition, typical pattern, illustrative example, counterexamples,
corrective questions, review techniques, potential impact, recommendation, and
literature sources.

The illustrative examples are synthetic. They are not quotations from real
people or from external datasets.

## Reproducing the inspection

From the project root:

```powershell
python scripts/inspect_datasets.py
python scripts/inspect_datasets.py --download-belief
python scripts/audit_dataset.py
```

The inspection script queries Hugging Face metadata, the public knowledge JSON,
and the ACL Anthology page when online. It reports what it can verify and does
not silently assume a dataset is suitable for supervised training.

The audit script reports split/label counts, exact text/reasoning/scenario
duplicates, cross-split scenario and group leakage, provenance coverage, and
TF-IDF near-duplicate pairs. It is read-only and writes
`data/development/biaslens_dev_audit.json`.

## Attribution and licence notes

- This repository's synthetic development data and original knowledge summaries
  are part of the BiasLens project.
- External datasets remain governed by their own licences and terms. Review
  those terms before downloading, redistributing, or training on them.
- The CC BY-NC-SA 4.0 concept library is **not** redistributed here. Its
  non-commercial and share-alike terms would not automatically apply to this
  repository because the content was not copied.
- No external benchmark is used to support real-world performance claims.
