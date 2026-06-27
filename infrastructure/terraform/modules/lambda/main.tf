variable "name_prefix" {
  type        = string
  description = "Name prefix for resources"
}

variable "iam_role_arn" {
  type        = string
  description = "ARN of the IAM execution role"
}

variable "region" {
  type        = string
  description = "AWS region"
}

data "archive_file" "lambda_zip" {
  type        = "zip"
  output_path = "${path.module}/../../../../lambda.zip"

  source {
    content  = file("${path.module}/../../../../lambda_function.py")
    filename = "lambda_function.py"
  }
  source {
    content  = file("${path.module}/../../../../parser.py")
    filename = "parser.py"
  }
  source {
    content  = file("${path.module}/../../../../enrichment.py")
    filename = "enrichment.py"
  }
  source {
    content  = file("${path.module}/../../../../history.py")
    filename = "history.py"
  }
  source {
    content  = file("${path.module}/../../../../storage.py")
    filename = "storage.py"
  }
  source {
    content  = file("${path.module}/../../../../analyzer.py")
    filename = "analyzer.py"
  }
  source {
    content  = file("${path.module}/../../../../planner.py")
    filename = "planner.py"
  }
  source {
    content  = file("${path.module}/../../../../approval.py")
    filename = "approval.py"
  }
  source {
    content  = file("${path.module}/../../../../runbooks/cloudwatch_alarm.md")
    filename = "runbooks/cloudwatch_alarm.md"
  }
  source {
    content  = file("${path.module}/../../../../runbooks/deployment_failure.md")
    filename = "runbooks/deployment_failure.md"
  }
  source {
    content  = file("${path.module}/../../../../runbooks/terraform_failure.md")
    filename = "runbooks/terraform_failure.md"
  }
}

resource "aws_lambda_function" "ops_copilot" {
  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  function_name    = "${var.name_prefix}-function"
  role             = var.iam_role_arn
  handler          = "lambda_function.lambda_handler"
  runtime          = "python3.12"
  timeout          = 60
  memory_size      = 256

  tags = {
    Environment = var.name_prefix
  }
}

output "lambda_function_arn" {
  value       = aws_lambda_function.ops_copilot.arn
  description = "ARN of the deployed Lambda function"
}

output "lambda_name" {
  value       = aws_lambda_function.ops_copilot.function_name
  description = "Name of the deployed Lambda function"
}
