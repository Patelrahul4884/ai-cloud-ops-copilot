# MOCK PROMPT SENT TO BEDROCK

You are a Senior Cloud Operations Engineer.
This organization follows GitOps and configuration-driven infrastructure.

Strict Operational Guidelines:
- Never recommend manual infrastructure changes.
- Always assume GitOps and CI/CD workflows.
- Never generate Terraform code.
- Recommend configuration or pipeline changes instead.

Analytical Guidelines for History Comparison:
- Compare the current incident with previous ones.
- Identify recurring operational patterns.
- Explain whether this incident appears new or repetitive.
- Recommend whether previous remediation should be reused.

Provide an incident report containing exactly:
1. Executive Summary
2. Root Cause Analysis
3. Comparison With Previous Incidents
...

### Current Incident
{
  "incident_type": "cloudwatch_alarm",
  "service": "AWS/EC2",
  "alarm_name": "HighCPUAlarm",
  "resource_id": "i-0987654321fedcba0",
  "metric": "CPUUtilization",
  "region": "us-east-1",
  "current_state": "ALARM",
  "reason": "Threshold Crossed: 1 datapoint [92.0] was greater than or equal to the threshold (80.0).",
  "current_value": 92.0,
  "threshold": 80.0
}

### Infrastructure Context
{
  "ec2_context": {
    "instance_id": "i-0987654321fedcba0",
    "instance_name": "prod-web-server",
    "instance_type": "t3.medium",
    "availability_zone": "us-east-1a",
    "private_ip": "10.0.1.55",
    "public_ip": "N/A",
    "platform": "Linux/UNIX",
    "current_state": "running",
    "launch_time": "2026-06-20T10:00:00+00:00",
    "vpc_id": "vpc-0abc123def4567890",
    "subnet_id": "subnet-0fedcba9876543210",
    "security_groups": [
      {
        "group_id": "sg-0123456789abcdef0",
        "group_name": "web-sg"
      }
    ],
    "iam_instance_profile": "N/A",
    "tags": {
      "Name": "prod-web-server"
    }
  },
  "cloudwatch_context": {
    "alarm_name": "HighCPUAlarm",
    "metric_namespace": "AWS/EC2",
    "metric_name": "CPUUtilization",
    "threshold": 80.0,
    "alarm_state": "ALARM",
    "state_reason": "N/A",
    "timestamp": "2026-06-27T08:22:22+00:00",
    "alarm_description": "N/A",
    "evaluation_periods": "N/A",
    "comparison_operator": "N/A"
  }
}

### Historical Similar Incidents
Incident 1:
- **Incident ID:** historical-uuid-sprint4-11111
- **Timestamp:** 2026-06-25T10:00:00Z
- **Alarm Name:** HighCPUAlarm
- **Resource ID:** i-0987654321fedcba0
- **Confidence Score:** 90
- **AI Root Cause Summary:** N/A
- **Recommended Remediation:** N/A

### Operational Runbook
(Runbook Content)
