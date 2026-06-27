# Deployment and Operations Guide - AI Cloud Operations Copilot

This guide outlines how to configure, validate, deploy, and manage the AI Cloud Operations Copilot in AWS using Infrastructure as Code (Terraform) and Continuous Integration (GitHub Actions).

---

## 🛠️ Local Environment Setup

Before deploying, configure your local environment for testing:

1. **Prerequisites:**
   - Install Python 3.12 or newer.
   - Install Terraform CLI (version 1.0.0+).
   - Configure AWS CLI credentials locally (SSO/IAM).

2. **Virtual Environment & Dependencies:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   *(Note: For local development, install `boto3`, `pytest`, and `ruff`)*

3. **Running Local Linting and Tests:**
   ```bash
   # Verify code style compliance
   ruff check .

   # Execute isolated unit tests (all AWS calls are mocked)
   pytest tests/
   ```

---

## 📦 Lambda Packaging Process

Our build process is fully automated via Terraform's `archive_file` data source.

- **Explicit Inclusion:** The zip contains only `lambda_function.py`, `parser.py`, `enrichment.py`, `history.py`, `storage.py`, `analyzer.py`, `planner.py`, `approval.py`, and the operational `runbooks/` folder.
- **Auto-Exclusion:** The packaging process excludes all temporary files, local markdown reports, `.git` history, `.venv` virtual environments, and python binary directories like `__pycache__` and `.pytest_cache`.
- **Location:** The package is outputted to the root directory as `lambda.zip`.

---

## ☁️ Terraform Infrastructure Deployment

We manage cloud resources via parameterized modules supporting multiple environments (`dev`, `test`, `prod`).

1. **Select Target Working Directory:**
   ```bash
   cd infrastructure/terraform
   ```

2. **Initialize Backend (Local or Remote S3):**
   ```bash
   terraform init
   ```

3. **Select/Create Environment Workspace:**
   We recommend using Terraform workspaces or environment-specific tfvars files.
   ```bash
   # Create a test workspace
   terraform workspace new test
   ```

4. **Verify Plan Details:**
   ```bash
   terraform plan -var="environment=test"
   ```

5. **Apply Configuration:**
   ```bash
   terraform apply -var="environment=test" -auto-approve
   ```

---

## 🚀 CI/CD Pipeline (GitHub Actions)

Our pipeline resides in [.github/workflows/ci.yml](file:///c:/Users/rahul/Documents/ai-cloud-ops-copilot/.github/workflows/ci.yml).

### Workflow Stages:
1. **Lint Check:** Lints Python files with Ruff to check syntax and standard formatting.
2. **Pytest Isolation:** Runs unit tests to ensure that parsing, database converters, and prompt-assemblers perform correctly.
3. **Terraform Format Compliance:** Runs `terraform fmt -check` to verify HCL formatting guidelines.
4. **Terraform Validation Compilation:** Invokes `terraform validate` to check configurations and test execution of the `archive_file` packaging logic.
5. **Artifact Storage:** Saves the generated `lambda.zip` build artifact with a 7-day retention period.

*Deployment remains manual for safety gates. When ready to release, download the ZIP package from the build run and apply Terraform.*

---

## 🔄 Rollback Strategy

In the event of an outage or configuration regression:

### 1. Lambda Code Rollback
- **Fast Rollback (AWS Console/CLI):** Update the Lambda function configuration directly to use the previous zip package artifact stored in the CI/CD build run history.
- **IaC Rollback:** Revert the Git commit that caused the regression. GitHub Actions will trigger, building a clean version of the previous code. Apply the updated Terraform configuration.

### 2. Infrastructure Drift Resolution
- If resource properties are modified out-of-band via AWS Console (e.g. security group rules adjusted manually):
  ```bash
  terraform plan -var="environment=prod"
  ```
  Terraform will detect the drift. Run:
  ```bash
  terraform apply -var="environment=prod" -auto-approve
  ```
  This will reset AWS settings back to the GitOps source of truth.

---

## 🔑 IAM Permissions reference

The execution role created by the IAM sub-module requires the following permission boundaries:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "BedrockAccess",
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:Converse"
      ],
      "Resource": "arn:aws:bedrock:us-east-1::foundation-model/us.amazon.nova-lite-v1:0"
    },
    {
      "Sid": "DynamoDBAccess",
      "Effect": "Allow",
      "Action": [
        "dynamodb:PutItem",
        "dynamodb:GetItem",
        "dynamodb:Scan"
      ],
      "Resource": "arn:aws:dynamodb:*:*:table/CloudOpsIncidents"
    },
    {
      "Sid": "InfrastructureEnrichment",
      "Effect": "Allow",
      "Action": [
        "ec2:DescribeInstances",
        "cloudwatch:DescribeAlarms"
      ],
      "Resource": "*"
    },
    {
      "Sid": "CloudWatchLogs",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:*:*:*"
    }
  ]
}
```
