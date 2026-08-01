# Architecture

```mermaid
flowchart LR
  U[Browser] --> CF[CloudFront / static web]
  U --> ALB[HTTPS ALB]
  ALB --> API[FastAPI on ECS/Fargate]
  API --> PG[(PostgreSQL / RDS)]
  API --> S3[(S3 garment images)]
  API --> R[(Redis / ElastiCache)]
  API --> OIDC[OIDC provider]
  R --> W[Celery worker on ECS/Fargate]
  W --> PG
  W --> S3
  W --> AI[Vision model API]
  API -. traces / metrics .-> OTEL[OpenTelemetry collector/backend]
  W -. traces / metrics .-> OTEL
```

The backend is a modular monolith. `auth`, `wardrobe`, `wear_tracking`, `insights`, `recommendations`, `media`, and `users` have separate models, schemas, persistence, and service boundaries where business logic warrants it. HTTP routes own transport concerns; SQL and domain rules live below them. Redis is used only for asynchronous work and rate limiting, not as a second source of truth.

Wear is event-based. `wear_events` is immutable from the product's perspective, so wear count, last wear, cost per wear, dormancy, and before/after remodeling outcomes remain auditable. Images live in S3-compatible object storage; PostgreSQL stores ownership and object metadata. AI jobs store provider/model identity, prompt version, state, latency, errors, structured output, and user outcomes.
