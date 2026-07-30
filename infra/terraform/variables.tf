variable "project" {
  type    = string
  default = "wardrobe"
}

variable "environment" {
  type    = string
  default = "prod"
}

variable "aws_region" {
  type    = string
  default = "us-west-2"
}

variable "vpc_cidr" {
  type    = string
  default = "10.40.0.0/16"
}

variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "redis_node_type" {
  type    = string
  default = "cache.t4g.micro"
}

variable "multi_az" {
  type    = bool
  default = false
}

variable "image_tag" {
  type    = string
  default = "latest"
}

variable "api_domain" {
  type    = string
  default = "api.example.com"
}

variable "route53_zone_id" {
  type    = string
  default = ""
}

variable "api_certificate_arn" {
  type    = string
  default = ""
}

variable "oidc_issuer" {
  type    = string
  default = "https://example.invalid/"
}

variable "oidc_audience" {
  type    = string
  default = "wardrobe-api"
}

variable "oidc_jwks_url" {
  type    = string
  default = "https://example.invalid/.well-known/jwks.json"
}

variable "oidc_authority" {
  type    = string
  default = "https://example.invalid/"
}

variable "oidc_client_id" {
  type    = string
  default = "wardrobe-web"
}
