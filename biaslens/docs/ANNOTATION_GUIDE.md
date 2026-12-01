# Annotation Guide and Dataset Plan

This guide defines how BiasLens annotation should be collected, reviewed, and
documented. It applies to the current synthetic development set and to any
future real-world or externally sourced data.

Machine-readable schema: [`annotation_schema.json`](annotation_schema.json)  
Dataset audit report: [`../DATASET_AUDIT.md`](../DATASET_AUDIT.md)

## 1. Task definition

Annotators read a decision scenario and the person's written reasoning, then
mark whether the reasoning contains textual evidence associated with one or more
of six cognitive-bias patterns.

Annotators label **the reasoning text**, not the person. They do not infer
personality, mental health, protected characteristics, intent, or whether the
final decision was correct. A label means: "this reasoning contains a pattern
consistent with the named bias." It does not mean: "this person is biased."

The six model labels are:

- `confirmation_bias`
- `anchoring_bias`
- `availability_heuristic`
- `overconfidence_bias`
- `in_group_bias`
- `sunk_cost_fallacy`

Two additional outcomes are not model labels:

- `no_clear_bias`: the text has enough context, but no bias pattern meets the
  annotation standard.
- `insufficient_context`: the scenario or reasoning is too short, vague, or
  incomplete to support any label.

## 2. Label definitions and decision rules

**Rule:** Evaluate the reasoning and available evidence, not the person. Do not infer hidden psychological states, protected characteristics, or judge based on outcome alone. Ordinary disagreement or confidence is not sufficient.

### Confirmation bias

Evidence that the reasoning selectively seeks, remembers, interprets, or
presents information that supports an existing belief while discounting
contradictory information.

**Supports positive:**
- explicitly ignoring or dismissing contrary evidence;
- asking only for confirming feedback;
- interpreting ambiguous evidence as support for the preferred view;
- summarizing only favorable results.

**Supports negative:**
- considers contradictory evidence explicitly
- seeks disconfirming information
- updates based on contrary data

**Common false positives:**
- stating a conclusion confidently
- citing supporting evidence without selective treatment
- disagreement with others

**Uncertainty:** If both sides considered equally, likely negative/no_clear.  
**Multiple labels:** Can co-occur with others if each has evidence.

### Anchoring bias

Evidence that an initial number, estimate, offer, or framing disproportionately
pulls later judgments toward it.

**Supports positive:**
- later estimates remain close to a first number without independent justification;
- first offer/forecast treated as reference with small unexplained adjustments;
- anchoring to initial value despite new information

**Supports negative:**
- revises substantially based on new evidence
- uses multiple independent anchors
- justifies adjustment with reasoning

**Common false positives:**
- using prior estimate as one input among several
- reasonable starting points with justification

**Uncertainty:** Small adjustments may be reasonable if justified.  
**Multiple labels:** Possible if combined with other patterns.

### Availability heuristic

Evidence that ease of recall, recent exposure, vividness, or a memorable example
is treated as a probability or frequency estimate.

**Supports positive:**
- "last time this happened" used as base rate
- recent/dramatic case treated as representative
- risk estimates driven mainly by recall ease

**Supports negative:**
- cites base rates or systematic data
- mentions example but also broader evidence
- uses population statistics

**Common false positives:**
- using relevant examples as illustration
- citing recent data

**Uncertainty:** Distinguish illustration from frequency estimation.  
**Multiple labels:** Can co-occur.

### Overconfidence bias

Evidence that confidence, certainty, precision, or competence is asserted beyond
what the stated evidence supports.

**Supports positive:**
- precise forecasts with no uncertainty/base rate
- "certain"/"no chance" without support
- dismissing downside risk due to self-assessed expertise

**Supports negative:**
- states uncertainty appropriately
- gives ranges/probabilities with caveats
- acknowledges limitations

**Common false positives:**
- making a clear recommendation
- calibrated confidence with supporting evidence

**Uncertainty:** Strong confidence can be justified if evidence is strong.  
**Multiple labels:** Possible.

### In-group bias

Evidence that favoritism toward a similar, familiar, or belonging group drives
the evaluation, allocation, or interpretation.

**Supports positive:**
- preferring mainly due to shared affiliation
- treating out-group as less credible by default
- applying different standards

**Supports negative:**
- uses relevant shared experience as one criterion among many
- names group without differential treatment
- objective criteria drive decision

**Common false positives:**
- relevant domain familiarity
- network referrals with merit-based evaluation

**Uncertainty:** Only label observable differential treatment. **Do not infer protected characteristics.**  
**Multiple labels:** Possible.

### Sunk-cost fallacy

Evidence that prior investment of money, time, effort, or reputation is used as
a reason to continue a course of action despite negative expected value.

**Supports positive:**
- "already spent so much" as main reason to continue
- continuing to avoid admitting loss
- escalation justified by past investment not future return

**Supports negative:**
- considers past costs only for accounting/tax
- continues because new evidence shows positive expected value
- evaluates future ROI independently

**Common false positives:**
- switching costs with future justification
- contractual obligations

**Uncertainty:** Focus on reason given - future value vs past investment.  
**Multiple labels:** Possible.

## 3. Decision order

Apply these steps in order:

1. **Insufficient context first.** If the text cannot support a reliable
   judgment, use `insufficient_context` and stop. Do not guess.
2. **Check for at least one bias pattern.** Use the definitions above. Multiple
   bias labels are allowed when each has its own textual support.
3. **No pattern:** use `no_clear_bias`. This is a limited negative result, not
   proof of objectivity.
4. **Never combine outcomes.** `no_clear_bias` and `insufficient_context` must
   be the only label in the record.
5. **Do not use "other."** If a pattern does not fit, record `no_clear_bias` and
   explain the gap in the notes for taxonomy review.

## 4. Evidence spans

Every bias label should have at least one supporting evidence span when the text
contains one.

Rules:
- Quote text exactly as it appears in `scenario` or `reasoning`.
- Keep spans minimal: the smallest phrase or sentence that supports the label.
- Store field, quote, start, and end offsets. Verify that
  `field_text[start:end] == quote`.
- Prefer spans that describe the reasoning process, not generic background.
- Do not mark a span merely because it contains a bias-related word.
- If the evidence is diffuse, use the best single span and note the uncertainty.
- `no_clear_bias` and `insufficient_context` normally have no evidence spans.

## 5. Confidence and notes

Use `confidence` as annotator confidence, not model confidence:

- `high`: clear pattern, direct textual evidence, little ambiguity.
- `medium`: pattern is present but could be explained another way.
- `low`: borderline; retain only if the adjudicator agrees.

Notes must be short, factual, and free of personal judgments. Use notes to flag
taxonomy gaps, sarcasm, translation issues, or possible PII. Do not copy
sensitive personal details into notes.

## 6. Annotation workflow

1. **Prepare the batch.** Assign stable `record_id` and `group_id` values before
   annotation. Keep related templates, conversations, or users in one group.
2. **Independent annotation.** Each record receives at least one independent
   annotation. At least 20% of the final dataset receives two independent
   annotations.
3. **Adjudication.** A third annotator resolves disagreements and records the
   resolution in `adjudication`. Adjudication must not be used to force
   agreement or to hide genuine ambiguity.
4. **Quality review.** Check schema validity, exact evidence offsets, label
   constraints, and group leakage before merging.
5. **Freeze a version.** Hash the final file and record the hash in the manifest
   and evaluation report.
6. **Split after annotation.** Split by `group_id`, never by row, and verify
   exact-text, scenario, and group leakage are zero.

LLM outputs may be used for pre-annotation suggestions only if every suggestion
is independently reviewed by a human. LLM output is never ground truth.

## 7. Sampling plan for 1,000 to 2,000 examples

Start with the existing 128 synthetic examples as a pipeline fixture; they are
not the target evaluation set.

Target composition:

| Segment | Minimum | Notes |
| --- | ---: | --- |
| Six bias patterns | 200 per label | Multi-label records count toward each label |
| `no_clear_bias` | 200 | Balanced negative examples are essential for calibration |
| `insufficient_context` | 150 | Rule-based examples; keep them out of model metrics |
| Hard negatives | 200 | Vague, neutral, technical, or concise reasoning |
| Source/style diversity | 300 | Different domains, lengths, and writing styles |

Practical collection:
- 40% hand-authored or consented internal scenarios;
- 30% public, licence-compatible text with PII removal and documented terms;
- 30% synthetic templates only after a human rewrites and reviews them for
  naturalness and label validity.

Do not scrape personal journals or social media without consent and a lawful
basis. Do not use external benchmark data for training when its card prohibits
it. The `tum-nlp/cognitive-biases-in-llms` benchmark remains evaluation-only.

Each source must record `source`, `source_id`, `source_url`, `license`,
`group_id`, and `synthetic`. Missing provenance is a blocking validation error
for any mixed-source release.

## 8. Quality targets

Report these with every dataset release:

- Cohen's kappa or Krippendorff's alpha per label on double-annotated records.
- Adjudication rate and the distribution of resolved labels.
- Schema-validity rate and exact-offset validity rate.
- Duplicate and near-duplicate counts, including cross-split pairs.
- Label support by split.
- Percentage of records with complete provenance.
- Human review status for any LLM-assisted pre-annotations.

Do not claim inter-annotator reliability without reporting the measure, sample
size, and label-level results.

## 9. Known taxonomy risks

- Cognitive biases overlap; multi-label annotation is expected.
- Cognitive distortions, logical fallacies, and biases are different constructs.
  Do not silently map between them.
- Sarcasm, hypotheticals, reported speech, and role-play can look like bias.
  Annotators should label the reasoning being evaluated, not quoted views that
  the writer rejects.
- Culture, dialect, brevity, and translation can change how a pattern appears.
  Record language and style notes; do not treat them as bias evidence.
- A clean text can still reflect an unobserved biased process. The label is a
  text-pattern judgment, not a diagnosis.

## 10. Review checklist

Before a batch is accepted:

- [ ] All records validate against `annotation_schema.json`.
- [ ] No record combines `no_clear_bias` or `insufficient_context` with another
      label.
- [ ] Every evidence span is an exact substring with valid offsets.
- [ ] No exact or scenario duplicates cross split boundaries.
- [ ] No `group_id` crosses split boundaries.
- [ ] Double-annotation coverage is at least 20%.
- [ ] Adjudication notes exist for every resolved disagreement.
- [ ] Provenance and licence fields are complete.
- [ ] Synthetic and external data are clearly marked.
- [ ] The dataset audit report and manifest are regenerated.
