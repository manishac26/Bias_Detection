# Original Scenario Protocol

**Status:** Draft (no scenarios created under this protocol yet)  
**Guideline version:** v1.0.0  
**Purpose:** Govern creation/commissioning of purpose-created decision scenarios for human annotation.

## Principles
- **Originality**: Scenarios must be original or clearly adapted with documented provenance.
- **Reasoning-focused**: Present enough context for evaluating reasoning, not just outcomes.
- **Neutral by default**: Do not write to "trick" or force a bias; include neutral/evidence-supported cases.
- **No keyword forcing**: Avoid relying on bias-associated keywords as sole evidence.
- **Multi-label possible**: Allow multiple biases if justified by text.
- **Context-aware**: Include insufficient-context cases when appropriate.
- **Privacy-first**: No unnecessary personal, sensitive, or identifying information.
- **Separation of concerns**: Writer intent must never be exposed to annotators.

## Requirements for each scenario
- **IDs**: Stable `example_id` and stable `group_id` (group prevents cross-split leakage of variants).
- **Text**: `scenario` (situation) and `reasoning` (the argument/judgment to evaluate). Add context as needed.
- **Provenance**: `source` (e.g., `purpose-created`), `source_id`, `authorship` (creator identifier or role), `creation_method` (`written_by_author`/`commissioned`/`adapted_with_permission`), `original_or_adapted` (`original`/`adapted`).
- **Permissions**: `permission_status` (`unknown`/`requested`/`granted`/`denied`/`not_applicable`), `license` (explicit), `consent_status`, `pii_review_status`.
- **Quality**: `quality_review_status` (`pending`/`approved`/`rejected`), `duplicate_check_status` (`pending`/`clear`/`flagged`), `ready_for_annotation` (boolean, only true if all gates pass).
- **Traceability**: `revision_of` (null or example_id), `revision_history` (array of changes), `withdrawn` (bool), `withdrawn_reason` (if withdrawn).
- **No leakage**: `intended_labels` (writer's guess) MUST be stored separately in a non-annotation export location and NEVER included in annotator exports.

## Creation guidelines
- Write plausible, everyday/business/technical decisions with concrete facts.
- Include cases where correct/evidence-based reasoning exists (neutral).
- Include ambiguous cases where multiple conclusions reasonable.
- Include insufficient-context cases (too vague to judge).
- Vary domains and writing styles.
- Do not copy third-party text unless `adapted_with_permission` with written permission and redistribution rights.
- Redact any accidental PII immediately.

## Prohibited
- Fabricating annotations
- Labeling by writer intent
- Exposing writer notes to annotators
- Copying copyrighted material without permission
- Including sensitive personal data
- Claiming natural occurrence for purpose-created scenarios

## Workflow
1. Draft scenario with all required metadata (status `draft`)
2. Complete permissions/PII review → `awaiting_permission` or proceed
3. Quality review (clarity, context sufficiency, no PII) → `awaiting_quality_review`
4. Register in collection manifest
5. Export annotation-neutral version (strip intended_labels/writer_notes)
6. Independent annotation (≥2) → import separately
7. Agreement + adjudication → eligible export only if approved
8. Never cross-split within group_id

**This protocol is not a legal contract.** Legal sufficiency requires review by appropriate parties.
