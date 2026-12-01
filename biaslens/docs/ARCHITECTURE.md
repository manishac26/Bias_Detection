# Architecture

BiasLens is a single-page React client backed by a local FastAPI service. The
model, knowledge library, database, and uploads all live on the same machine by
default. There is no required external service.

## Request lifecycle

```text
React form
   │  POST /api/analyze
   ▼
FastAPI route (validation, input limits)
   │
   ▼
AnalysisService
   ├─ context assessment (length/word rules)
   ├─ ModelService.predict()
   │     ├─ TF-IDF transform
   │     ├─ calibrated one-vs-rest logistic regression
   │     ├─ per-label threshold decisions
   │     └─ positive-term extraction
   ├─ evidence localization (exact character spans)
   ├─ ExplanationService (templates, optional LLM)
   ├─ SQLite persistence
   └─ response with model/version/threshold/disclaimer
```

The response includes the predictions, calibrated scores, selected labels,
evidence spans, warnings, model metadata, and a disclaimer. The client renders
the same result component for a fresh analysis and for stored history.

## Backend modules

| Module | Responsibility |
| --- | --- |
| `app/api/` | Thin route handlers; request/response validation and HTTP status mapping |
| `app/core/` | Settings, paths, logging; loads `.env` and `BIASLENS_*` variables |
| `app/database/` | SQLAlchemy engine, session factory, and stored-analysis model |
| `app/ml/dataset.py` | Canonical schema, parsers, validation, leakage checks, split assignment |
| `app/ml/classifier.py` | TF-IDF, logistic regression, calibration, validation threshold tuning, term contributions |
| `app/ml/evaluation.py` | Multi-label metrics, per-class confusion counts, evidence-localization check |
| `app/ml/explain.py` | Sentence segmentation and exact-offset evidence quotes |
| `app/services/analysis_service.py` | Orchestrates context gate, prediction, explanation, persistence |
| `app/services/model_service.py` | Loads/reloads artifact and metadata; reports availability |
| `app/services/training_service.py` | Locks and validates training; development or uploaded data |
| `app/services/dataset_service.py` | Safe upload handling, schema validation, previews, tokens |
| `app/services/explanation_service.py` | Deterministic explanations and optional provider integration |
| `app/services/knowledge_service.py` | Loads the local bias library |

## Frontend modules

| Module | Responsibility |
| --- | --- |
| `src/App.tsx` | Routes: analyze, history, model, knowledge, not-found |
| `src/components/Layout.tsx` | Responsive shell, navigation, model-status indicator |
| `src/components/ResultView.tsx` | Shared report: outcome, evidence, warnings, metadata |
| `src/components/PredictionCard.tsx` | Confidence, evidence, explanation sections |
| `src/components/HighlightedText.tsx` | Exact-span highlighting with label legend |
| `src/pages/AnalyzePage.tsx` | Input form, examples, submit, loading/error states |
| `src/pages/HistoryPage.tsx` | Search, filtering, pagination, details, delete |
| `src/pages/ModelPage.tsx` | Status, evaluation, limitations, dataset tools |
| `src/pages/KnowledgePage.tsx` | Searchable bias library |
| `src/api.ts` | Typed fetch client and error normalization |

## Trust boundaries

- **Browser → API:** CORS allowlist; all inputs validated server-side; JSON body
  size and text lengths bounded.
- **API → upload:** extension, size, parse, schema, label, duplicate, and leakage
  checks. Uploaded content is data, never executed.
- **API → local files:** fixed configured paths; upload tokens are issued only
  after validation and consumed by retraining.
- **API → optional LLM:** disabled by default. When enabled, only the explanation
  request leaves the machine; classification remains local. The response records
  `llm_used`.
- **Model → user:** every result carries a disclaimer, demonstration-mode flag,
  model version, and threshold. Evidence is described as associative, not causal.

## Data model

A stored analysis keeps the scenario, reasoning, optional alternatives and
criteria, outcome, selected labels, full prediction payload, scores, warnings,
demonstration flag, model version, LLM flag, disclaimer, and timestamp. The
database is local SQLite; no user accounts or remote synchronization exist.

## Failure behavior

- Missing model: startup may train the demonstration model; otherwise the API
  reports the model unavailable and analysis returns a clear service error.
- Missing evaluation: `/api/evaluation` returns `available=false` with a notice;
  the UI never fabricates metrics.
- Model/evaluation mismatch: the API adds a stale-evaluation warning.
- Calibration failure: scores are returned as uncalibrated rather than being
  mislabeled as probabilities.
- Invalid upload or insufficient training data: validation errors are returned;
  the active model is not replaced.
- Optional LLM failure: deterministic explanations remain available.

## Design system

The interface uses a neutral slate base, teal primary actions, amber caution
states, and rose signals for detected patterns. Labels have consistent icons and
colors across analysis, history, and the model page. Result pages are responsive
and print reasonably in a narrow viewport, with explicit warnings and limitations
near the output rather than hidden in documentation.

## Extension points

- Add labels in the knowledge JSON, canonical label list, schemas, and training
  data; retrain and re-evaluate.
- Replace the classifier behind `ModelService` while preserving prediction
  contracts and evidence metadata.
- Add a provider adapter for another explanation service behind
  `LLMProvider`.
- Add migrations or PostgreSQL by changing `BIASLENS_DATABASE_URL` and adding an
  Alembic migration workflow; the current SQLite setup is intentionally small.
