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
