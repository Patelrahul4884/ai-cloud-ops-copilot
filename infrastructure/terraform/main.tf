terraform {
  required_version = ">= 1.0.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

locals {
  name_prefix = "${var.environment}-${var.project_name}"
}

module "iam" {
  source      = "./modules/iam"
  name_prefix = local.name_prefix
  region      = var.aws_region
}

module "dynamodb" {
  source      = "./modules/dynamodb"
  name_prefix = local.name_prefix
}

module "lambda" {
  source       = "./modules/lambda"
  name_prefix  = local.name_prefix
  iam_role_arn = module.iam.lambda_role_arn
  region       = var.aws_region
}

module "eventbridge" {
  source              = "./modules/eventbridge"
  name_prefix         = local.name_prefix
  lambda_function_arn = module.lambda.lambda_function_arn
  lambda_name         = module.lambda.lambda_name
}
