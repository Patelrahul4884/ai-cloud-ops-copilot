# Terraform Failure Runbook

Possible causes:
- Configuration out of sync with actual AWS environment (state drift)
- Missing or deleted target resource (e.g. subnet, VPC, security group)
- IAM permission constraints in the pipeline
- Resource limits reached (e.g. quota limits)

Investigation:
1. Identify the failing resource name and AWS error code (e.g., NotFound, Unauthorized).
2. Inspect the Terraform state file or run `terraform refresh`.
3. Compare resource presence in the AWS Console for the given ID.
4. Review pipeline execution logs for environment variables and secrets.

Typical remediation:
- Recreate or sync the missing AWS resource.
- Update the variable/resource ID in the Terraform code.
- Run `terraform import` to sync drift.
- Request AWS Service Quota increases if limits are hit.
