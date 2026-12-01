# BiasLens

BiasLens is a local-first, explainable cognitive-bias detector for written
decision reasoning. It classifies text against six bias patterns, highlights the
sentences that influenced the prediction, explains the result, and stores the
analysis in a local SQLite database.

> **This is not a diagnosis.** Outputs are probabilistic text-pattern estimates
> from a small synthetic demonstration dataset. They are not psychological
> assessments, measures of a person's character, or evidence of wrongdoing.

## What it does

- Detects six patterns: confirmation bias, anchoring bias, availability
  heuristic, overconfidence bias, in-group bias, and sunk-cost fallacy.
- Returns calibrated multi-label probabilities with a visible decision
  threshold.
- Highlights exact evidence spans in the scenario and reasoning.
- Explains the signal, its potential impact, an alternative interpretation, and
  a review recommendation.
- Flags insufficient context instead of forcing a prediction.
- Stores analyses locally with search, label filters, detail views, and delete.
- Exposes genuine held-out metrics, per-label results, and evidence-localization
  checks; it never invents evaluation numbers.
- Supports optional dataset validation and model retraining.

## Stack

| Layer | Technology |
| --- | --- |
| API | FastAPI, Pydantic v2, SQLAlchemy, SQLite |
| ML | scikit-learn TF-IDF + one-vs-rest logistic regression, Platt calibration |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, lucide-react |
| Tests | pytest, FastAPI TestClient |
| Deployment | Local PowerShell commands or Docker Compose |

## Quick start (Windows PowerShell)

The repository includes a trained demonstration model and evaluation file, so
you can start immediately.

### 1. Backend

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Optional: audit the data, rebuild the demonstration model, and refresh metrics.
python scripts/audit_dataset.py
python scripts/train_model.py
python scripts/evaluate_model.py

cd backend
uvicorn app.main:app --reload --port 8000
```

The API is at `http://127.0.0.1:8000`; interactive docs are at
`http://127.0.0.1:8000/docs`.

If the model file is missing, backend startup automatically trains the synthetic
demonstration model when `BIASLENS_AUTO_TRAIN_DEMO=true`.

### 2. Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` to the backend on port `8000`.

### 3. Tests

From the project root:

```powershell
python -m pytest
```

## Docker

Docker Desktop must be running:

```powershell
docker compose up --build
```

Open `http://localhost:5173`. The frontend's nginx container proxies `/api` to
the backend. SQLite history persists in the `biaslens-runtime` volume. Stop with
`Ctrl+C`, then remove containers with `docker compose down` (add `-v` to remove
the database volume).

If port `8000` or `5173` is already in use, override the host ports:

```powershell
$env:BACKEND_PORT="8001"; $env:FRONTEND_PORT="5174"
docker compose up --build
```

## Configuration

Settings are read from environment variables with the `BIASLENS_` prefix, plus a
project-root `.env` file. Copy `.env.example` to `.env` if you want to change
defaults.

| Variable | Default | Purpose |
| --- | --- | --- |
| `BIASLENS_ENVIRONMENT` | `development` | Runtime label reported by the app |
| `BIASLENS_DATABASE_URL` | `sqlite:///backend/biaslens.db` | SQLAlchemy database URL |
| `BIASLENS_MODEL_PATH` | `models/biaslens_baseline.joblib` | Model artifact |
| `BIASLENS_MODEL_METADATA_PATH` | `models/model_metadata.json` | Model metadata |
| `BIASLENS_EVALUATION_PATH` | `models/evaluation.json` | Evaluation report |
| `BIASLENS_DEVELOPMENT_DATASET_PATH` | `data/development/biaslens_dev.jsonl` | Demo data |
| `BIASLENS_UPLOAD_DIR` | `data/processed/uploads` | Validated uploads |
| `BIASLENS_AUTO_TRAIN_DEMO` | `true` | Train if no model is found |
| `BIASLENS_ALLOW_TRAINING` | `true` | Allow retraining endpoints |
| `BIASLENS_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed origins |
| `BIASLENS_MIN_REASONING_CHARS` | `40` | Insufficient-context rule |
| `BIASLENS_MIN_REASONING_WORDS` | `8` | Insufficient-context rule |
| `BIASLENS_MAX_DATASET_MB` | `5` | Upload limit |
| `BIASLENS_LLM_PROVIDER` | `none` | Optional explanation provider |
| `BIASLENS_LLM_API_KEY` | empty | Optional provider key |
| `BIASLENS_LLM_MODEL` | empty | Optional provider model |
| `BIASLENS_LLM_BASE_URL` | `https://api.openai.com/v1` | Provider base URL |

The frontend can use `VITE_API_BASE_URL` (see `frontend/.env.example`). The
default `/api` works with the Vite proxy and Docker nginx proxy.

### Optional LLM explanations

The app works fully without an LLM. Explanations default to deterministic
templates. If you explicitly configure a provider, the analysis text is sent to
that provider for the explanation only; classification remains local. The
response records whether an LLM was used. Never commit API keys.

## API

All application endpoints are under `/api`.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Health and model readiness |
| `GET` | `/api/biases` | Knowledge library |
| `POST` | `/api/analyze` | Analyze scenario + reasoning |
| `GET` | `/api/analyses` | Paginated history, search, label filter |
| `GET` | `/api/analyses/{id}` | Stored analysis detail |
| `DELETE` | `/api/analyses/{id}` | Delete stored analysis |
| `GET` | `/api/model/status` | Version, thresholds, training metadata |
| `POST` | `/api/model/train` | Retrain from development data or validated upload |
| `GET` | `/api/evaluation` | Held-out evaluation report |
| `POST` | `/api/dataset/validate` | Validate an uploaded dataset |

## Project layout

```text
biaslens/
├── backend/
│   ├── app/
│   │   ├── api/            # Route modules
│   │   ├── core/           # Settings and logging
│   │   ├── database/       # SQLAlchemy session/model
│   │   ├── knowledge/      # bias library JSON
│   │   ├── ml/             # Dataset, classifier, evaluation, evidence
│   │   ├── schemas/        # Pydantic request/response schemas
│   │   └── services/       # Analysis, model, training, explanation
│   └── tests/              # API and ML tests
├── data/development/       # Synthetic development dataset + manifest
├── docs/                   # Architecture and implementation notes
├── frontend/               # React + Vite application
├── models/                 # Demonstrator model, metadata, evaluation
├── scripts/                # Inspect, prepare, train, evaluate
├── DATA_SOURCES.md
├── MODEL_CARD.md
├── docker-compose.yml
├── requirements.txt
└── pytest.ini
```

## Demonstration metrics

The current demonstration model is
`biaslens-tfidf-lr-20261027T065400Z-74d0f9e2`. Its thresholds are `0.40` for every
model label, selected on the validation split.

| Metric | Precision | Recall | F1 |
| --- | --- | --- | --- |
| Macro | 0.556 | 0.569 | 0.495 |
| Micro | 0.579 | 0.550 | 0.564 |

The application-level outcome metric treats any predicted bias as
`bias_detected` and the absence of a predicted bias as `no_clear_bias`:

| Outcome metric | Value |
| --- | ---: |
| Precision | 0.867 |
| Recall | 0.722 |
| F1 | 0.788 |
| Accuracy | 0.682 |

Evaluation split: 22 synthetic test examples with gold bias or `no_clear_bias`
labels (the 12 `insufficient_context` records are rule-based and excluded).
Evidence overlap: 1.000 on 11 checked predictions.

These numbers verify that the pipeline works. They are **not** real-world
performance estimates. Confirmation bias still scores 0 F1, and the test split
is tiny. See [MODEL_CARD.md](MODEL_CARD.md) for the full breakdown and
limitations, [DATASET_AUDIT.md](DATASET_AUDIT.md) for the audit, and
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the request flow and trust
boundaries.

## Data transparency

- Headline training/evaluation uses a hand-authored synthetic dataset only.
- Six bias labels are trained. `no_clear_bias` is an outcome and supplies
  all-negative training examples; `insufficient_context` is rule-based and
  excluded from model metrics.
- Splitting is deterministic and group-aware; exact text, scenario, and explicit
  group leakage are rejected.
- The `tum-nlp/cognitive-biases-in-llms` benchmark is evaluation-only and is not
  used for training.
- The Belief-and-Biases-Bench adapter is optional and not used for headline
  metrics.
- The knowledge library uses original summaries; external concept libraries are
  reference-only.
- Run `python scripts/audit_dataset.py` to regenerate the leakage, duplicate,
  provenance, and near-duplicate report.
- See [DATA_SOURCES.md](DATA_SOURCES.md) for provenance, licences, and exclusion
  decisions, [docs/ANNOTATION_GUIDE.md](docs/ANNOTATION_GUIDE.md) for the
  annotation plan, and [docs/ANNOTATION_PILOT.md](docs/ANNOTATION_PILOT.md) for
  the pilot workflow.

### Annotation workflow (CLI)
```powershell
# 1) Validate/import annotations
python scripts/annotation_import.py annotations.jsonl --report reports/import.json --output reports/normalized.jsonl

# 2) Check agreement
python scripts/annotation_agreement.py annotations_combined.jsonl --output reports/agreement.json --summary reports/agreement.txt

# 3) Adjudicate
python scripts/annotation_adjudicate.py --adjudications adjudications.json --example-id EXAMPLE-001 --adjudicator-id ADJ1 --guideline-version v1.0.0 --rationale "..." --labels confirmation_bias --status adjudicated

# 4) Audit
python scripts/audit_dataset.py
```

## Privacy and security

- Analyses stay in local SQLite; uploads stay under `data/processed/uploads`.
- No telemetry, analytics, or remote logging.
- LLM use is opt-in and reports `llm_used` in every response.
- Uploaded datasets are type/size checked, parsed without executing content, and
  validated before training.
- No protected-characteristic inference and no automated decisions about people.
- API keys belong in environment variables, never in the frontend or repository.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `python` not found | Install Python 3.11+ and ensure it is on `PATH` |
| PowerShell blocks activation | Run `Set-ExecutionPolicy -Scope Process Bypass` for the session |
| `Model unavailable` | Run `python scripts/train_model.py`, then restart the API |
| Model page says evaluation missing | Run `python scripts/evaluate_model.py` |
| Upload rejected | Check required `text` or `scenario`/`reasoning`, labels, and 5 MB limit |
| Frontend cannot reach API | Confirm backend is on port `8000`; check the Vite proxy |
| Port already in use | Use `--port 8001` for the API and update the proxy, or stop the other process |
| Stale Docker code | Rebuild with `docker compose up --build` |

## Ethical use

Use BiasLens to prompt reflection and better review, not to label people,
screen candidates, allocate benefits, or justify punishment. A high score is a
reason to examine the reasoning more closely; a low score is not proof of
objectivity. Always keep a human decision-maker accountable.
