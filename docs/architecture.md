# Architecture

## Design goals

- Keep model frameworks, the database, and HTTP concerns outside the core use case.
- Make costly and gated model loading lazy and observable.
- Treat linguistic assertions as evidence with provenance, not as hidden model behaviour.
- Allow every reasoning layer to be enabled independently and measured independently.

## Backend layers

| Layer | Responsibility |
| --- | --- |
| `domain` | Immutable translation and analysis records. |
| `application` | The translation orchestration use case and dependency ports. |
| `infrastructure` | Transformers, SQLAlchemy, lexical WSD, grammar, Sandhi, and fuzzy adapters. |
| `presentation` | FastAPI schemas, routes, error translation, and dependency wiring. |

`TranslateText` is deliberately unaware of FastAPI, PyTorch, and SQLAlchemy. Dependencies are supplied through protocols (`Translator`, `TranslationRepository`, `AmbiguityAnalyzer`, `GrammarValidator`, and `ConfidenceScorer`).

## Request lifecycle

1. Validate a bounded English source string at the API boundary.
2. Optionally identify ambiguous tokens and select a context-sensitive lightweight sense.
3. Send the original text plus optional sense hints to the neural translator.
4. Optionally inspect Sanskrit output for initial grammar and Sandhi violations.
5. Combine neural, semantic, and grammar evidence into a confidence score.
6. Persist the full result and return it with warnings and stage evidence.

## Deployment topology

`frontend` serves the built React bundle through Nginx; `api` runs Uvicorn/FastAPI; `db` runs PostgreSQL 16. The frontend calls the API through an explicit `VITE_API_BASE_URL`, while the API uses a database URL from the environment. Persist the Hugging Face cache as a volume in cloud deployments to avoid model redownloads.

## Extension rules

- Add linguistic knowledge as data plus deterministic tests.
- Never silently mutate a candidate in the Sandhi stage; record each correction and preserve the original candidate.
- Calibrate confidence against human-labelled data before using it to decide regeneration.
- Version datasets, model IDs, prompts/generation settings, and rule-set versions in every evaluation run.
