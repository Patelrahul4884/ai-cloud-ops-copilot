# Building an AI Cloud Operations Copilot on AWS with Bedrock, EventBridge, Lambda, Terraform, and GitHub Actions

## Introduction

In modern site reliability engineering (SRE), alert fatigue is a persistent challenge. When a critical CPU spike, disk depletion, or deployment failure occurs, engineers are often flooded with raw JSON logs and generic pager alerts. They must then manually query AWS APIs, locate relevant runbooks, search database histories for past resolutions, and apply hotfixes. This manual triage creates operational delay.

To resolve this, we built the **AI Cloud Operations Copilot**—an event-driven decision support system. The Copilot intercepts raw EventBridge infrastructure alerts, enriches them with real-time AWS configurations, searches similar database history, processes them against operational runbooks using **Amazon Bedrock (Nova Lite)**, and structures GitOps-friendly remediation plans routed through a human approval workflow.

This article details how to construct the complete Copilot pipeline from scratch on AWS, managing it with **Terraform** and **GitHub Actions**.

---

## 🏗️ Event-Driven Architecture Overview

The system operates as a serverless operations pipeline:

1. **Trigger:** A CloudWatch Alarm changes state (e.g., from `OK` to `ALARM`) and publishes a state change event.
2. **Routing:** Amazon EventBridge intercepts the event and triggers an AWS Lambda function.
3. **Execution Pipeline (Lambda):**
   - **Parser (`parser.py`):** Normalizes nested alarm data into a standard schema.
   - **Enrichment (`enrichment.py`):** Queries live AWS APIs (EC2 and CloudWatch) to retrieve instance tags, IPs, security groups, and thresholds.
   - **History Retrieval (`history.py`):** Scans Amazon DynamoDB to fetch similar past alarms.
   - **AI Correlation (`analyzer.py`):** Loads operational runbooks and prompts Bedrock (`us.amazon.nova-lite-v1:0`) using the Converse API.
   - **Remediation Planner (`planner.py`):** Standardizes the AI's recommendations into dataclass-validated candidate actions (cost impact, risk, and validation steps).
   - **Approval Queue (`approval.py`):** Initializes the workflow state to `Pending`.
   - **Archiving (`storage.py`):** Saves the incident, enrichment data, report, and plan map to DynamoDB, while outputting summaries to CloudWatch Logs.

```text
EventBridge Event -> AWS Lambda (Parser -> Enrichment -> History -> Runbook)
                          ↓
                   Amazon Bedrock (Converse API)
                          ↓
                   Remediation Planner (Structured Options)
                          ↓
               DynamoDB Incident Repository (Pending State)
                          ↓
               Operations Dashboard (Operator Sign-off) -> GitOps Execution
```

---

## 🛠️ Code Implementations

Let’s review the core modules that power our intelligent operational agent.

### 1. Context Enrichment Layer (`enrichment.py`)
Rather than relying only on the alarm's text, we query live AWS APIs using `boto3`. If a CPU alert triggers on an EC2 instance, we query its configuration details:

```python
def enrich_ec2(instance_id, region, session):
    client = session.client("ec2", region_name=region)
    try:
        response = client.describe_instances(InstanceIds=[instance_id])
        instance = response["Reservations"][0]["Instances"][0]
        return {
            "instance_id": instance_id,
            "instance_name": get_tag_value(instance.get("Tags", []), "Name"),
            "instance_type": instance.get("InstanceType"),
            "availability_zone": instance["Placement"]["AvailabilityZone"],
            "private_ip": instance.get("PrivateIpAddress"),
            "current_state": instance["State"]["Name"],
            "vpc_id": instance.get("VpcId"),
            "tags": {t["Key"]: t["Value"] for t in instance.get("Tags", [])}
        }
    except Exception as e:
        return {"instance_id": instance_id, "error": str(e)}
```

### 2. Historical Intelligence (`history.py`)
To prevent "groundhog day" incidents, the Copilot scans the DynamoDB table for matching alarm names or resource IDs, extracting previous root causes and resolutions using regular expressions:

```python
def extract_section(report_text, keywords):
    pattern = r"^\s*\d+\.\s*(?:" + "|".join(keywords) + r").*?$(.*?)(?=^\s*\d+\.\s*|\Z)"
    match = re.search(pattern, report_text, re.MULTILINE | re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else ""
```

### 3. Remediation Planner & Approvals (`planner.py`, `approval.py`)
To prevent unauthorized infrastructure alterations, the AI outputs structured JSON remediation candidates. These are parsed into typed dataclasses:

```python
@dataclass
class CandidateAction:
    action_id: str
    description: str
    risk: str
    confidence: int
    estimated_operational_impact: str
    estimated_cost_impact: str
    rollback_strategy: str
    suggested_validation_steps: str
```

The approval queue records human operator signatures and transitions status states (`Pending` -> `Approved` -> `Executed`) in DynamoDB using update expressions:

```python
def update_approval_status(incident_id, status, approved_by, execution_notes, selected_action_id, session):
    table = session.resource("dynamodb").Table("CloudOpsIncidents")
    timestamp = datetime.now(timezone.utc).isoformat()
    table.update_item(
        Key={"incident_id": incident_id},
        UpdateExpression="SET approval_status = :status, approved_by = :ab, approval_timestamp = :at, selected_action = :sa, execution_notes = :en",
        ExpressionAttributeValues={
            ":status": status,
            ":ab": approved_by,
            ":at": timestamp,
            ":sa": selected_action_id,
            ":en": execution_notes
        }
    )
    return True
```

---

## ☁️ Deploying with Terraform

To make the system deployable from an empty AWS account, we modularized our HCL files.

### Automated ZIP packaging in `lambda/main.tf`
Instead of using manual zip scripts, Terraform packages the code bundle dynamically. Using explicit file inclusions prevents the packaging of local `.venv` or temporary log directories:

```hcl
data "archive_file" "lambda_zip" {
  type        = "zip"
  output_path = "${path.module}/../../../../lambda.zip"

  source {
    content  = file("${path.module}/../../../../lambda_function.py")
    filename = "lambda_function.py"
  }
  source {
    content  = file("${path.module}/../../../../planner.py")
    filename = "planner.py"
  }
  # ... additional source files and runbooks ...
}
```

Deploying to multiple environments is managed via variable prefixes:
```bash
terraform init
terraform apply -var="environment=prod" -auto-approve
```

---

## 🚀 CI/CD Pipeline (GitHub Actions)

We automated code checks, testing, and validations using GitHub Actions:

```yaml
name: CI Pipeline
on: [push, pull_request]

jobs:
  lint-and-test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    - uses: actions/setup-python@v5
      with:
        python-version: '3.12'
    - name: Install Dependencies
      run: pip install ruff pytest boto3 botocore
    - name: Run Ruff Linter
      run: ruff check .
    - name: Run Pytest
      run: pytest tests/
    - uses: hashicorp/setup-terraform@v3
    - name: Terraform Validate
      run: |
        terraform -chdir=infrastructure/terraform init -backend=false
        terraform -chdir=infrastructure/terraform validate
```

---

## 📸 The Operations Console (React + Flask)

We constructed a high-fidelity, dark-themed operations dashboard with a glassmorphism theme using **React (Vite)** and a **Flask** API server.

- **Incident Feed:** Displays real-time alerts indexed in DynamoDB.
- **AI report reader:** Renders the 9-section analysis clearly.
- **Interactive Planner:** Highlights candidate options, operational cost, and risk, prompting the DevOps engineer for sign-off.
- **Simulator Mode:** If the AWS database is offline, the React frontend loads structured mock alerts, allowing offline demonstrations.

---

## 🔑 Human-in-the-Loop Security & Rationale

Why route AI recommendations through a human gate?

1. **Validation Against Hallucinations:** Large language models can occasionally recommend invalid parameters. The human review gate serves as a circuit breaker.
2. **Preventing Configuration Drift:** Direct API changes by AI bypass version control. The Copilot recommends **GitOps-compatible changes** (e.g. updating scale values in repositories) instead of direct AWS mutations.
3. **Auditable Logs:** Every state transition records the operator signature, timestamp, and ticket references in DynamoDB.

---

## 🗺️ Roadmap to Autonomy

In future iterations, the approval gate can be upgraded to trigger automated pull requests:
1. If the AI confidence score is **> 95%** and the risk level is **Low**, the Lambda will checkout the variables repository.
2. It will open a Git branch, update the variable parameters (e.g., desired capacity to 4), and submit a pull request.
3. Engineers review and merge the PR, which triggers CI/CD to apply configurations securely.
