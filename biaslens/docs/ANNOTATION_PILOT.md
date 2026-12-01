# Annotation Pilot Protocol

**Guideline version:** v1.0.0  
**Target:** 60–100 independently sourced examples (collection target, not fabricated)  
**Status:** Prepared; not yet executed

## Goals
- Create an auditable workflow for real human annotation
- Achieve >=20% double-annotation coverage
- Export adjudicated, provenance-complete examples for potential training
- Validate the full pipeline end-to-end without fabricating data

## Pilot composition (targets)
| Category | Target | Notes |
| --- | ---: | --- |
| confirmation_bias | 10-15 | Include cases where evidence contradicts belief |
| anchoring_bias | 8-12 | First number/offer effects |
| availability_heuristic | 8-12 | Recency/vividness vs base rates |
| overconfidence_bias | 8-12 | Certainty without support |
| in_group_bias | 5-10 | Observable favoritism only, no demographic inference |
| sunk_cost_fallacy | 8-12 | Past costs vs future value |
| Neutral/no_clear | 10-15 | Well-reasoned conclusions |
| Ambiguous | 5-10 | Genuinely unclear |
| Insufficient context | 3-5 | Too short/vague |

Multi-label examples are expected and allowed.

## Sourcing
**Do not fabricate examples.** Acceptable sources:
- Publicly licensed scenarios with permission
- Purpose-created scenarios by project team with documented license
- Consented, de-identified real examples

For each example record:
- `source`, `source_id`, `group_id` (keep related items together)
- `license` (explicit)
- `consent_status` (unknown/consented/not_applicable/rejected)
- `pii_review_status` (unknown/reviewed/approved/blocked/not_applicable)
- Collection method and permissions notes

## Workflow (CLI)
1. **Prepare examples** - Create JSONL with source metadata (no annotations). Use `docs/templates/annotation_template.jsonl`
2. **Export for annotation** - Use `scripts/annotation_import.py` to validate, or prepare files per annotator
3. **Independent annotation** - Each annotator labels independently without seeing others
4. **Import** - `python scripts/annotation_import.py <annotator1.jsonl> --report reports/a1.json`
5. **Check duplicates/coverage** - Review reports
6. **Agreement** - `python scripts/annotation_agreement.py annotations_combined.jsonl --output reports/agreement.json --summary reports/agreement.txt`
7. **Adjudicate** - `python scripts/annotation_adjudicate.py --adjudications adjudications.json --example-id <id> ...`
8. **Export clean set** - Use adjudication workflow to produce eligible examples
9. **Audit** - `python scripts/audit_dataset.py` (or audit combined dataset)

## Quality rules
- Missing labels ≠ negative
- All six labels explicit booleans
- Multi-label allowed
- `insufficient_context` separate
- Unresolved disagreements excluded unless policy says otherwise
- Original judgments never overwritten
- Evidence spans must match exact text
- No cross-contamination between annotators
- Stable IDs, consistent group IDs

## Governance checklist
- [ ] Source permissions documented
- [ ] License explicit
- [ ] Consent reviewed if real data
- [ ] PII review completed
- [ ] Redaction plan if needed
- [ ] Annotator confidentiality agreed
- [ ] Storage/retention defined
- [ ] No sensitive PII collected unnecessarily

## Acceptance criteria
- [ ] Export and annotate >=1 example by 2 annotators
- [ ] Both import without overwriting
- [ ] Invalid labels/evidence rejected
- [ ] Coverage reported
- [ ] Disagreements reviewable and adjudicable
- [ ] Agreement script runs, flags small samples
- [ ] Adjudicated export passes audit
- [ ] Provenance/group IDs preserved
- [ ] Tests and build pass

**Note:** A successful pilot proves workflow usability, not model accuracy.  
**Current state:** No real examples collected, no external data downloaded, no annotation sessions completed. All sources in register are unapproved or require permission.
