output "image_bucket" {
  value = aws_s3_bucket.images.id
}

output "database_secret_arn" {
  value     = aws_secretsmanager_secret.database_url.arn
  sensitive = true
}

output "redis_secret_arn" {
  value     = aws_secretsmanager_secret.redis_url.arn
  sensitive = true
}

output "ai_secret_arn" {
  value     = aws_secretsmanager_secret.ai_api_key.arn
  sensitive = true
}

output "api_ecr_repository" {
  value = aws_ecr_repository.api.repository_url
}

output "worker_ecr_repository" {
  value = aws_ecr_repository.worker.repository_url
}

output "ecs_cluster_name" {
  value = aws_ecs_cluster.main.name
}

output "api_service_name" {
  value = aws_ecs_service.api.name
}

output "worker_service_name" {
  value = aws_ecs_service.worker.name
}

output "api_task_definition_arn" {
  value = aws_ecs_task_definition.api.arn
}

output "web_bucket" {
  value = aws_s3_bucket.web.id
}

output "cloudfront_distribution_id" {
  value = aws_cloudfront_distribution.web.id
}

output "web_url" {
  value = "https://${aws_cloudfront_distribution.web.domain_name}"
}

output "api_url" {
  value = "https://${var.api_domain}"
}

output "private_subnet_ids" {
  value = aws_subnet.private[*].id
}

output "app_security_group_id" {
  value = aws_security_group.app.id
}
