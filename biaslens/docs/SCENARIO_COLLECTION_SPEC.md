# Scenario Collection Specification

**Target:** 60–100 pilot scenarios (subject to availability)  
**Status:** Planned - not collected  
**Guideline version:** v1.0.0

## Goals
- Cover reasoning patterns across 6 bias categories
- Include neutral, multi-label, ambiguous, insufficient-context cases
- Ensure independence from external benchmarks
- Maintain group-aware splitting and provenance

## Planning matrix (desired coverage, not quotas enforced)
| Category | Desired (pilot) | Notes |
| --- | --- | --- |
| confirmation_bias | 8-12 | Look for selective search/evidence |
| anchoring_bias | 6-10 | First value/reference point effects |
| availability_heuristic | 6-10 | Recency/vividness vs base rates |
| overconfidence_bias | 6-10 | Certainty without support |
| in_group_bias | 4-8 | Observable favoritism only |
| sunk_cost_fallacy | 6-10 | Past vs future value |
| Neutral/evidence-supported | 15-20 | Well-reasoned, no clear bias |
| Ambiguous | 5-10 | Multiple reasonable views |
| Insufficient context | 3-6 | Too vague to judge |

Multi-label allowed. Don't force equal counts.

## Domains (suggested)
- Hiring/recruiting, vendor selection, project decisions
- Medical/health (no personal cases), personal finance (general)
- Technical/design tradeoffs, legal/general reasoning
- Everyday consumer decisions

## Leakage prevention
- **Separate storage**: `intended_labels`, `writer_notes` stored in non-export location
- **Export filter**: Annotation export strips writer intent
- **Group isolation**: `group_id` keeps variants together; never split across sets
- **Independent labeling**: Annotators see only scenario/reasoning/context

## Collection workflow
1. Register scenario in manifest with full provenance
2. Quality review (PII, clarity, context)
3. Mark `approved_for_annotation` only if gates pass
4. Export neutral JSONL for annotators
5. Two independent annotations
6. Import separately → agreement → adjudication
7. Eligible export passes audit

## Quality gates
- [ ] example_id/group_id unique/stable
- [ ] authorship + creation_method documented
- [ ] permission_status != unknown (or explicitly justified)
- [ ] license explicit
- [ ] pii_review_status approved/not_applicable
- [ ] no PII detected
- [ ] duplicate/near-duplicate check done
- [ ] intended_labels not in annotation export
- [ ] withdrawn=false for eligible

## Statuses
- `draft`, `awaiting_permission`, `awaiting_quality_review`, `approved_for_annotation`, `rejected`, `withdrawn`

## Notes
- Purpose-created ≠ naturally occurring
- Final labels from annotators only
- Legal approval required separately
- No scenarios created yet
