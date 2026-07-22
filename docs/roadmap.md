# Delivery roadmap

## Version 1 — Working translator (implemented)

- FastAPI `POST /api/v1/translate`, OpenAPI documentation, history endpoint, health/readiness probes.
- IndicTrans2 adapter selected by configuration; an offline demo adapter only for smoke testing.
- React UI, PostgreSQL persistence, Docker Compose, CI, and backend tests.

**Exit criteria:** approved model token is configured, representative translations succeed, API p95 latency and GPU/CPU memory are measured in the target environment, and expert spot-checks establish a baseline.

## Version 2 — Ambiguity detection

- Replace the seed lexicon with a versioned WordNet/IndoWordNet-backed candidate store.
- Train/evaluate a cross-lingual WSD ranker on annotated English contexts.
- Pass structured sense constraints to a fine-tuned model or reranker; do not rely on natural-language hints alone.

**Exit criteria:** WSD accuracy and downstream translation improvement are both measured against the Version 1 baseline.

## Version 3 — Grammar and Sandhi

- Build a finite-state morphological analyser and a versioned Paninian rule inventory with citations.
- Validate kāraka, vibhakti, gender, number, person, tense/mood, and agreement from parser output.
- Introduce constrained candidate reranking and auditable Sandhi rewrite rules.

**Exit criteria:** rule precision/recall is reported per category and a Sanskrit expert signs off on correction policy.

## Version 4 — Confidence and regeneration

- Calibrate model uncertainty, WSD certainty, and grammar scores on held-out labelled data.
- Learn fuzzy memberships/rules from calibration findings, retain a deterministic fallback, and log the decision trace.
- Generate an alternate candidate only when calibrated policy permits it; cap retries and return both candidates for audit.

**Exit criteria:** calibration error, abstention rate, and regeneration win rate meet pre-registered targets.

## Version 5 — Research-grade optimisation

- Reproducible data/model cards, experiment tracking, human evaluation, error-analysis dashboard, and public demo.
- Fine-tune or adapt the baseline on licensed Sanskrit parallel data, then compare against frozen baselines.
- Security review, load test, observability, model cache strategy, and cloud rollout.
