# Sanskrita — English to Sanskrit neuro-symbolic translator

Sanskrita is a production-oriented monorepo for English → Sanskrit translation. It pairs an IndicTrans2 neural baseline with isolated, opt-in neuro-symbolic stages: lexical ambiguity analysis, Paninian grammar checks, Sandhi validation, and fuzzy confidence scoring.

## Status

**Version 1 is implemented:** an API, React interface, translation history, containerised PostgreSQL deployment, tests, and a pluggable IndicTrans2 adapter. The later reasoning stages have stable interfaces and safe initial implementations, but remain feature-flagged until their linguistic coverage is expanded and evaluated.

## Quick start

### Docker (recommended)

1. Copy `.env.example` to `.env`.
2. Accept the model conditions for `ai4bharat/indictrans2-en-indic-dist-200M` at Hugging Face and set `HF_TOKEN` in `.env`.
3. Run `docker compose up --build`.
4. Open [http://localhost:8080](http://localhost:8080). API documentation is at [http://localhost:8000/docs](http://localhost:8000/docs).

The model downloads on the first translation request and requires about 1.1 GB. For an offline UI/API smoke test, set `TRANSLATOR_BACKEND=demo`; it intentionally supports only a small fixed phrase set and is not a translation model.

### Local development

Backend (Python 3.12):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev,model]" # use ".[dev]" when running the demo adapter
$env:TRANSLATOR_BACKEND = "demo"
uvicorn app.main:app --reload
```

Frontend (Node 20+):

```powershell
cd frontend
npm install
npm run dev
```

## Architecture

```text
React SPA → FastAPI routes → Translate use case → Neural translator port
                                      ├──────→ ambiguity analyser (optional)
                                      ├──────→ grammar/Sandhi validator (optional)
                                      ├──────→ fuzzy confidence scorer (optional)
                                      └──────→ SQLAlchemy repository → PostgreSQL
```

See [architecture.md](docs/architecture.md), [roadmap.md](docs/roadmap.md), and [evaluation.md](docs/evaluation.md).

## Model choice

The default adapter is configured for AI4Bharat `ai4bharat/indictrans2-en-indic-dist-200M`, which supports Sanskrit as `san_Deva`. The checkpoint is MIT-licensed but gated on Hugging Face, so deployments must supply an approved access token. The adapter is behind a port, allowing a fine-tuned checkpoint or a different compatible translator to replace it without changing API or domain code.

## Quality and safety

This system generates Sanskrit text but does not claim philological correctness. The grammar and confidence stages are decision support, not proof. Use expert review for publication, education, legal, religious, or scholarly material, and collect human evaluations before enabling automatic regeneration.
