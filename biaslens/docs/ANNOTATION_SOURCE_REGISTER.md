# Annotation Source Register

**Date:** 2026-10-27  
**Purpose:** Track candidates for pilot collection; no sources approved for bulk ingestion.

## Status definitions
- `approved_for_pilot` - Verified permissions + license; suitable for pilot
- `approved_with_restrictions` - Usable with documented constraints
- `requires_permission` - Need explicit permission from publisher
- `requires_privacy_review` - May contain personal/sensitive data
- `unverified` - Not inspected or evidence missing
- `rejected` - Not suitable

## Candidates

| Source ID | Publisher / Reference | Verification Date | Intended Purpose | License / Permission Evidence | Permitted Uses | Prohibited Uses | Personal Data | Origin | Grouping Strategy | Bias Categories | Collection Method | Status | Reason / Unresolved |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tum-nlp-biases-llms | [TUM NLP](https://huggingface.co/datasets/tum-nlp/cognitive-biases-in-llms) | 2026-10-27 | LLM evaluation benchmark | HF API: cc-by-sa-4.0; dataset card states eval-only, not for training/fine-tuning | Research/eval per card | Training/fine-tuning per card | Unknown | Benchmark prompts (synthetic/control-treatment) | Unclear | Some of 6 (choice-based) | Do not download | rejected | Eval-only per card; choice-based schema not free-text reasoning; CC-BY-SA compatibility unclear |
| belief-biases-bench | [Shirinap123](https://huggingface.co/datasets/Shirinap123/Belief-and-Biases-Bench) | 2026-10-27 | Synthetic conversations | HF API: apache-2.0 | Permissive but task mismatch | None obvious from license | Possible PII unlikely (synthetic) | Synthetic GPT-4o-mini | user_id/groupable | 5/6 (no overconfidence) | Do not download | rejected | Synthetic, conversation-level, no evidence spans, missing class |
| cognitive-biases-knowledge | [cognitive-biases.github.io](https://cognitive-biases.github.io/data/) | 2026-10-27 | Reference knowledge | CC BY-NC-SA 4.0; mixed generated/reviewed | Reference only | Commercial/training unclear under NC-SA; redistribution restrictions | None expected | Mixed | N/A | Concepts only | Reference only | rejected | Reference-only; NC-SA restrictions; not decision texts |
| c-journal-distortions | [ACL Anthology 2024.lrec-main.286](https://aclanthology.org/2024.lrec-main.286/) | 2026-10-27 | Cognitive distortions | Not verified | Unknown | Unknown | Possible | Journal entries | Unknown | Distortions (not biases) | Do not download | rejected | Different construct; no verified dataset/license/download |
| purpose-created-pilot | Project team | 2026-10-27 | Pilot scenarios | To be assigned per scenario (e.g., CC0 or project license) | To be determined | To be determined | Must be none/minimal | Purpose-created | Scenario family/group_id | All 6 + neutral/insufficient | Create with review | requires_privacy_review | No examples created yet; must document license/PII review |

## Notes
- No external datasets downloaded.
- Public accessibility ≠ permission to train/redistribute.
- Legal compliance requires evidence; automated checks are insufficient.
- Prefer purpose-created, de-identified scenarios with explicit licenses.
