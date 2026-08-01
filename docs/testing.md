# Testing strategy

Backend unit tests cover schemas, recommendation thresholds, event idempotency, analytics behavior, and security contracts. CI runs Alembic from an empty real PostgreSQL database and verifies the expected tables. Frontend tests use Vitest and React Testing Library. Playwright covers the primary browser journey: add garment photo, see it in the closet, log a wear, observe analytics, age the fixture data, trigger a mocked asynchronous reinvention, view structured ideas, and mark the item remodeled.

The model provider is never required for normal CI. `AI_MODE=mock` returns schema-valid deterministic output in the worker. `scripts/evaluate_ai.py` is a manual provider evaluation entrypoint backed by `evaluations/garments.json`.
