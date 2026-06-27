variable "environment" {
  type        = string
  description = "The target deployment environment (dev, test, prod)"
  default     = "dev"
}

variable "project_name" {
  type        = string
  description = "Name of the project"
  default     = "ai-cloud-ops-copilot"
}

variable "aws_region" {
  type        = string
  description = "The AWS region to deploy resources in"
  default     = "us-east-1"
}
