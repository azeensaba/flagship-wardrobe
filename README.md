# Flagship Wardrobe

Flagship Wardrobe is a production-style digital wardrobe SaaS. It tracks garments and immutable wear events, computes wardrobe utilization and cost-per-wear analytics, flags underused pieces with deterministic rules, and uses asynchronous vision-model jobs only when a user asks to reinvent a garment. Remodel events then measure whether that intervention changed subsequent wear behavior.

## Product

The web app has four primary surfaces: **My Closet**, **Add Item**, **Wardrobe Insights**, and **Donate or Reinvent**. Each item can log **Wore Today**, creating a timestamped event rather than mutating a counter. Underuse rules use 30/60/90-day thresholds with sentimental and seasonal exemptions. Reinvention requests accept a target style and return exactly three structured ideas: no sewing, beginner DIY, and major alteration.

## Architecture

```mermaid
flowchart TB
  Web[React + TypeScript + Vite] --> API[FastAPI modular monolith]
  API --> PG[(PostgreSQL)]
  API --> S3[(S3 / MinIO)]
  API --> Redis[(Redis)]
  Redis --> Worker[Celery worker]
  Worker --> AI[Vision model provider]
  Worker --> S3
  Worker --> PG
```

The backend domains are `auth/`, `wardrobe/`, `wear_tracking/`, `insights/`, `recommendations/`, `media/`, and `users/`. The application intentionally stays a modular monolith: one API, one database, and one worker deployment. See `docs/architecture.md` and `docs/database.md` for the detailed design.

## Local development

Requirements are Docker/Compose for the full stack, or Python 3.12 and Node 22 for individual services.

```bash
cp .env.example .env
docker compose up --build
```

The local stack exposes the web app on `http://localhost:5173`, API docs on `http://localhost:8000/docs`, MinIO on `http://localhost:9000`, and the MinIO console on `http://localhost:9001`. The API runs the full Alembic chain before serving. Local auth uses an explicitly development-only identity header; production sets `AUTH_MODE=oidc` and verifies OIDC JWTs.

For non-container development:

```bash
pip install -e 'apps/api[dev]'
cd apps/web && npm install
```

## Typed API contract

FastAPI is the contract source. Export OpenAPI and regenerate TypeScript definitions with:

```bash
./scripts/generate-api-types.sh
```

Frontend domain aliases import types from `src/api/schema.d.ts`; request/response contracts are not independently hand-maintained.

## Testing

```bash
cd apps/api && pytest
cd apps/web && npm test
cd tests/e2e && npm test
```

CI adds Ruff, formatting, mypy, TypeScript build checks, real-PostgreSQL migration/integration tests, Playwright smoke coverage, Docker image builds, Trivy, CodeQL, and Dependabot. See `docs/testing.md`.

## AI subsystem

Reinvention is asynchronous. The API creates a persisted job and recommendation record, then returns `202 Accepted`. Celery validates the uploaded image, invokes a vision provider through an isolated client, validates output against a strict Pydantic schema, stores latency/failure metadata, and retries transient failures. Expensive requests are Redis-rate-limited and idempotency-keyed. CI uses deterministic mock output; real-provider evaluation is manual.

## Analytics and measurement

PostgreSQL performs request-time aggregation with `COUNT`, `GROUP BY`, `MAX`, date windows, and `LAG`. Metrics include 30/60/90-day utilization, most/least worn pieces, dormant items, category utilization, average wear interval, cost per wear, remodel before/after counts, and recommendation success rate.

The important product measurement is behavioral: a remodel event creates a timestamp that splits wear history into comparable windows. The app can therefore report outcomes such as **1 wear in the 90 days before remodeling → 7 wears in the 90 days after** instead of merely claiming that an AI recommendation was generated.

## Production deployment

Terraform provisions a dedicated VPC, private application/data subnets, RDS PostgreSQL, encrypted ElastiCache Redis, private S3 image storage, ECR, ECS/Fargate API and worker services, an HTTPS ALB, private S3 static hosting, and CloudFront. Secrets are read from AWS Secrets Manager. GitHub Actions uses immutable Git-SHA image tags, runs Alembic as a one-off Fargate task, verifies the migration exit code, then rolls services forward and deploys the static frontend.

Infrastructure code is in `infra/terraform/`. Supply a real API domain, ACM certificate, Route 53 zone, OIDC settings, and a pre-bootstrapped GitHub OIDC deployment role. Populate the AI API key secret out-of-band before starting the production worker.

## Observability and security

The API emits JSON logs, request IDs, latency/error metrics, and OpenTelemetry traces/metrics. The worker records AI latency, failure counts, and background-job duration. Optional Sentry error capture is configured by DSN. The baseline includes restricted CORS, OIDC token verification, ownership-scoped queries, presigned object uploads, upload size/type policies plus worker-side image validation, non-root containers, secure headers, sanitized 500 responses, rate limiting, dependency scanning, and HTTPS in AWS.

## Performance

Targets are p95 under 300 ms for closet reads and wear writes and under 500 ms for insights at portfolio-scale traffic. `scripts/seed_load_test.py`, `scripts/load_test.py`, migration `010`, and `docs/performance.md` provide the repeatable benchmark path. The closet list was changed from an N+1 media/wear lookup pattern to a set-oriented PostgreSQL query; staging p95 numbers should be recorded only after measuring the deployed environment.

## Repository

```text
wardrobe/
├── apps/
│   ├── web/
│   └── api/
├── worker/
├── tests/e2e/
├── evaluations/
├── infra/terraform/
├── docker/
├── docs/
├── scripts/
├── .github/workflows/
├── docker-compose.yml
└── README.md
```

The Git history contains exactly **103 incremental commits**, progressing from runnable foundations through closet/wear analytics, deterministic recommendations, asynchronous AI, outcome measurement, CI/CD, observability, AWS/Terraform, performance work, and final architecture documentation.

## Deliberate trade-offs

There is no Kubernetes, Kafka, GraphQL, service mesh, event sourcing, custom password system, or microservice split. Those add operational cost without solving the current product's bottlenecks. PostgreSQL remains the source of truth, Celery handles only genuinely asynchronous work, and AI is confined to the workflow where nondeterministic generation creates clear user value and can be evaluated against later behavior.
