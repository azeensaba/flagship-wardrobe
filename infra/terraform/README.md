# Terraform deployment

Use a remote encrypted S3 backend with state locking. The deployment workflow expects a bootstrap state bucket, a GitHub OIDC deployment role, a valid API hostname/Route 53 zone, and an ACM certificate to exist or be supplied through the production environment variables. Those bootstrap resources are intentionally outside the application stack so Terraform is not responsible for the credentials and state store used to run itself.

Production deploys use immutable Git SHA image tags. The workflow creates ECR repositories if needed, builds and pushes the images, registers the new task definitions, runs `alembic upgrade head` as a one-off Fargate task, checks the task exit code, stores the environment-scoped AI provider secret in AWS Secrets Manager, and only then rolls the API and worker services forward. The static React build is uploaded to the private web bucket and CloudFront is invalidated afterward.

Register the CloudFront URL as an allowed redirect URI at the OIDC provider. Keep `AI_API_KEY` as a protected GitHub production-environment secret; the workflow copies it into the application Secret Manager secret so ECS tasks never receive it from source control.
