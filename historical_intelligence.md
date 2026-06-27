# Historical Incident Intelligence - System Documentation

This document describes how the AI Cloud Operations Copilot implements context-awareness by querying and summarizing past incidents to identify repetitive operational patterns and suggest validated remediations.

---

## 🏗️ Updated Architecture Flow

The system integrates DynamoDB history scans immediately before loading runbooks and building prompts:

```mermaid
graph TD
    subgraph AWS Cloud
      CWA[CloudWatch Alarm] -->|1. State Change| EB[EventBridge Rule]
      EB -->|2. Trigger| L[Lambda Function]
      
      subgraph Incident Enrichment & History
        L -->|3. Describe EC2/CW| AWS_APIs[AWS APIs]
        L -->|4. Scan Similar Incidents| DDB[(DynamoDB: CloudOpsIncidents)]
      end
      
      L -->|5. Compile & Send Prompt| BR[Amazon Bedrock Nova Lite]
      L -->|6. Save New Incident| DDB
      L -->|7. Log Output| CWL[CloudWatch Logs]
    end
```

---

## ⏱️ Execution Sequence with History Lookup

The timeline below details how the Lambda handler invokes history queries prior to Bedrock analysis:

```mermaid
sequenceDiagram
    autonumber
    participant AWS as AWS Resources
    participant EB as EventBridge
    participant L as Lambda Function
    participant DDB as DynamoDB (CloudOpsIncidents)
    participant Bedrock as Amazon Bedrock
    participant Logs as CloudWatch Logs

    AWS->>EB: State change event (e.g. Alarm)
    EB->>L: Invoke Lambda with event
    Note over L: Generate incident_id (UUID)<br/>Parse event to incident schema
    Note over L: Call enrichment.py to fetch resource context
    L->>DDB: Scan similar incidents (alarm_name, service, resource_id)
    DDB-->>L: Return matching records list
    Note over L: Filter out current incident_id<br/>Sort by timestamp descending<br/>Parse markdown sections to construct history summary
    Note over L: Load Runbook (e.g. cloudwatch_alarm.md)<br/>Compile 4-section Bedrock prompt
    L->>Bedrock: converse(modelId, messages)
    Bedrock-->>L: Return AI Incident Analysis Report
    L->>Logs: Print/log Analysis Report
    L->>DDB: Save new incident db_record
    DDB-->>L: Acknowledge write
    L-->>EB: Return 200 Success Response
```

---

## 🧠 Why Historical Context Improves AI Reasoning

Providing past operational logs to Bedrock solves typical LLM blind spots:

1. **Repetitive Issue Detection:**
   If a database server fails CPU metrics every Monday morning, the LLM can identify this chronic operational pattern instead of evaluating each event as an isolated occurrence.

2. **Remediation Feedback Loop:**
   By reviewing past remediation reports (e.g., "upgraded instance parameter memory"), the LLM can confirm whether the previous action succeeded or whether a different configuration change is required now.

3. **Reduced AI Hallucinations:**
   Seeding the prompt with verified operational facts from previous incidents establishes solid constraints, keeping recommendations focused on valid configs rather than generic suggestions.

4. **Accurate Confidence Grading:**
   The AI evaluates its own confidence based on the presence, documentation quality, and outcome reliability of historical records, leading to higher confidence scores for known issues and warning labels when operational history is scarce.

---

## 📝 Sample Historical Prompt

The prompt is structured into four distinct markdown blocks: [example_historical_prompt.md](file:///c:/Users/rahul/Documents/ai-cloud-ops-copilot/example_historical_prompt.md). Here is a condensed sample:

```markdown
You are a Senior Cloud Operations Engineer.
This organization follows GitOps and configuration-driven infrastructure.
...
Compare the current incident with previous ones provided under 'Historical Similar Incidents'.
Explain whether this incident appears new or repetitive.
Recommend whether previous remediation should be reused.

### Current Incident
{
  "incident_type": "cloudwatch_alarm",
  "service": "AWS/EC2",
  "alarm_name": "HighCPUAlarm",
  "resource_id": "i-0987654321fedcba0",
  "metric": "CPUUtilization",
  "current_value": 92.0,
  "threshold": 80.0
}

### Infrastructure Context
{
  "ec2_context": {
    "instance_id": "i-0987654321fedcba0",
    "instance_name": "prod-web-server",
    "instance_type": "t3.medium"
  }
}

### Historical Similar Incidents
Incident 1:
- **Incident ID:** historical-uuid-sprint4-11111
- **Timestamp:** 2026-06-25T10:00:00Z
- **Alarm Name:** HighCPUAlarm
- **Resource ID:** i-0987654321fedcba0
- **Confidence Score:** 90
- **AI Root Cause Summary:** CPU spiked to 95% due to a batch file processing loop.
- **Recommended Remediation:** Increase ASG parameters or adjust scale threshold.

### Operational Runbook
...
```

---

## 📄 Example AI Response with Historical Correlation

The generated analysis report is saved at [example_historical_analysis.md](file:///c:/Users/rahul/Documents/ai-cloud-ops-copilot/example_historical_analysis.md). Below is the formatted output:

```markdown
1. Executive Summary
High CPU alarm triggered on prod-web-server. This is a recurring issue.

2. Root Cause Analysis
CPU utilization spiked to 92.0% (crossing the 80.0% threshold) due to sustained workload on the server.

3. Comparison With Previous Incidents
This incident is repetitive. A similar CPU alarm triggered on this exact instance ID (i-0987654321fedcba0) 2 days ago (2026-06-25). Both incidents share the same threshold (80.0%) and service (AWS/EC2).

4. Infrastructure Context Summary
Instance prod-web-server is a t3.medium running in us-east-1a, private IP 10.0.1.55.

5. Business Impact
Potential response slowdown for API requests.

6. Recommended GitOps Configuration Changes
Since this is a recurring issue on the same instance, the previous remediation of scaling capacity was correct but needs modification. We recommend upgrading the instance type via GitOps variables in tfvars to t3.large, or reducing auto-scaling trigger periods.

7. Validation Steps
Verify metrics and evaluate state transitions.

8. Confidence Score
95

9. Historical Confidence Assessment
High. The historical incident (ID: historical-uuid-sprint4-11111) was well-documented with a 90% confidence score, and the root cause matches the behavior seen in this alert.
```
