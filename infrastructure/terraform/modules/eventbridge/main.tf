variable "name_prefix" {
  type        = string
  description = "Name prefix for resources"
}

variable "lambda_function_arn" {
  type        = string
  description = "ARN of the target Lambda function"
}

variable "lambda_name" {
  type        = string
  description = "Name of the target Lambda function"
}

resource "aws_cloudwatch_event_rule" "alarm_state_change" {
  name        = "${var.name_prefix}-alarm-rule"
  description = "Trigger Lambda on CloudWatch Alarm state changes"

  event_pattern = jsonencode({
    source        = ["aws.alarms"]
    "detail-type" = ["CloudWatch Alarm State Change"]
  })
}

resource "aws_cloudwatch_event_target" "lambda_target" {
  rule      = aws_cloudwatch_event_rule.alarm_state_change.name
  target_id = "TriggerLambda"
  arn       = var.lambda_function_arn
}

resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = var.lambda_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.alarm_state_change.arn
}
