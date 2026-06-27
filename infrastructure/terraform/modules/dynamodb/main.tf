variable "name_prefix" {
  type        = string
  description = "Name prefix for resources"
}

resource "aws_dynamodb_table" "incidents" {
  name         = "CloudOpsIncidents"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "incident_id"

  attribute {
    name = "incident_id"
    type = "S"
  }

  tags = {
    Environment = var.name_prefix
  }
}

output "table_name" {
  value       = aws_dynamodb_table.incidents.name
  description = "Name of the DynamoDB table"
}
