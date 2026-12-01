# Dataset Suitability Matrix

**Date:** 2026-10-27  
**Status:** Investigation complete; no real human-annotated training data downloaded/integrated.

## Summary
The current training set remains the synthetic `data/development/biaslens_dev.jsonl`. After inspecting candidate sources, none meet the bar for safe, direct integration as ground-truth training data for the six-bias task without significant transformation and governance work that cannot be completed without additional permissions/resources.

## Candidates

| Candidate | Verification Status | Intended Task | Label Compatibility | Provenance / License | Grouping / Leakage | Recommended Role | Unresolved Questions | Go/No-Go |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [tum-nlp/cognitive-biases-in-llms](https://huggingface.co/datasets/tum-nlp/cognitive-biases-in-llms) | verified | Evaluation benchmark for LLMs (control/treatment choice) | Partial - covers some biases but schema is choice-based prompts, not free-text decision reasoning with evidence spans for the 6-label task | CC BY-SA 4.0 (verified via HF API) | Unclear grouping; benchmark structure not aligned to train/val/test by user/group | research_only | Can we extract free-text reasoning? Are labels reliable ground truth for training? Does CC BY-SA compatibility fit redistribution? | **no-go** for training; eval-only per dataset card |
| [Shirinap123/Belief-and-Biases-Bench](https://huggingface.co/datasets/Shirinap123/Belief-and-Biases-Bench) | verified | Synthetic conversational data about beliefs/biases | Partial - 5/6 targets covered (missing overconfidence), conversation-level labels, no gold evidence spans | Apache-2.0 (verified via HF API) | Has persona/user-like fields (can derive group_id from user_id) | research_only / adapter exists | Is conversation-level label appropriate for sentence/reasoning classification? Can we get evidence spans? Need to verify exact schema/files | **no-go** for headline training; adapter exists but not used |
| [Cognitive Biases Knowledge Dataset](https://cognitive-biases.github.io/data/) | verified | Reference knowledge base (concepts) | Poor for direct classification - concepts/examples, mixed reviewed/generated, not labeled decision texts | CC BY-NC-SA 4.0 | No example-level grouping for training splits | research_only | Non-commercial/share-alike constraints; content not copied | **no-go** for training |
| [C-Journal Cognitive Distortions (LREC-COLING 2024)](https://aclanthology.org/2024.lrec-main.286/) | partially verified | Cognitive distortion detection/classification | **Not compatible** - 14 cognitive distortions, different construct from cognitive biases | Unknown/unclear from paper page; no verified public download/licence found | Unknown | unsuitable | Need verified dataset, licence, schema; mapping would be unjustified | **no-go** |

## Notes
- **No real human-annotated training data was downloaded or integrated.**
- TUM benchmark explicitly states not for training/fine-tuning (dataset card) - we respect this.
- Belief-and-Biases-Bench is synthetic (GPT-4o-mini) per docs.
- Distortions ≠ biases; no automatic relabeling.
- CC BY-NC-SA has restrictions incompatible with some uses; we treat as reference only.
- All candidates lack the combination of: free-text decision reasoning with evidence spans, human annotations suitable as ground truth for our 6 labels, clear group identity, and permissive licence for training.
