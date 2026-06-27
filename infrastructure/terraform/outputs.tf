output "lambda_function_name" {
  value       = module.lambda.lambda_name
  description = "The deployed Lambda function name"
}

output "dynamodb_table_name" {
  value       = module.dynamodb.table_name
  description = "The deployed DynamoDB Table name"
}
