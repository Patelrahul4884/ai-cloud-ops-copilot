# System Architecture - AI Cloud Operations Copilot

This document details the system design, data schema, execution flows, and benefits of adding a persistent incident storage layer.

---

## 🏗️ System Architecture Flow

The following diagram illustrates how alerts are propagated from CloudWatch, parsed, enriched, evaluated by Bedrock, and archived:

```mermaid
graph TD
    subgraph AWS Cloud
      CWA[CloudWatch Alarm] -->|1. State Change| EB[EventBridge Rule]
      EB -->|2. Trigger| L[Lambda Function]
      
      subgraph Incident Enrichment
        L -->|3. DescribeInstances| EC2[EC2 API]
        L -->|4. DescribeAlarms| CW[CloudWatch API]
      end
      
      L -->|5. Invoke converse| BR[Amazon Bedrock Nova Lite]
      L -->|6. Save Incident non-blocking| DDB[(DynamoDB: CloudOpsIncidents)]
      L -->|7. Print Logs| CWL[CloudWatch Logs]
    end
```

---

## 🗄️ DynamoDB Schema (`CloudOpsIncidents`)

We use a single-table design with a Partition Key (`HASH`) to quickly store and retrieve individual incidents.

| Attribute Name | DynamoDB Type | Description |
| :--- | :--- | :--- |
| **`incident_id`** (Partition Key) | `S` (String) | Unique UUIDv4 generated at runtime. |
| `timestamp` | `S` (String) | ISO-8601 UTC time of execution. |
| `alarm_name` | `S` (String) | Name of the triggering CloudWatch Alarm. |
| `incident_type` | `S` (String) | Classification type used to load matching runbooks. |
| `service` | `S` (String) | AWS Service Namespace (e.g., `AWS/EC2`). |
| `resource_id` | `S` (String) | Identifier of the affected resource (e.g., EC2 Instance ID). |
| `region` | `S` (String) | Target AWS region (e.g., `us-east-1`). |
| `infrastructure_context` | `M` (Map) | Enriched data collected from EC2 & CloudWatch APIs. |
| `analysis_report` | `S` (String) | Generated markdown report from Bedrock. |
| `confidence_score` | `N` (Number) | Integer score (0-100) parsed from Bedrock report. |
| `runbook_used` | `S` (String) | Name of the runbook file used (e.g., `cloudwatch_alarm`). |
| `model_name` | `S` (String) | Bedrock model identifier (e.g., `us.amazon.nova-lite-v1:0`). |
| `execution_duration_ms` | `N` (Number) | Total Lambda execution runtime in milliseconds. |
| `alarm_state` | `S` (String) | Current state of the alarm (e.g., `ALARM`). |
| `raw_event` | `M` (Map) | The complete incoming EventBridge payload for auditing. |

---

## ⏱️ Incident Lifecycle Sequence

The timeline below details the end-to-end processing of an alert:

```mermaid
sequenceDiagram
    autonumber
    participant AWS as AWS Resources
    participant EB as EventBridge
    participant L as Lambda Function
    participant EC2 as EC2 API
    participant CW as CloudWatch API
    participant Bedrock as Amazon Bedrock
    participant DDB as DynamoDB (CloudOpsIncidents)
    participant Logs as CloudWatch Logs

    AWS->>EB: State change event (e.g. Alarm)
    EB->>L: Invoke Lambda with event
    Note over L: Generate incident_id (UUID)<br/>Parse event to incident schema
    L->>EC2: DescribeInstances(InstanceId)
    EC2-->>L: Return instance metadata (IPs, VPC, Tags)
    L->>CW: DescribeAlarms(AlarmName)
    CW-->>L: Return alarm definition & metrics
    Note over L: Load Runbook (e.g. cloudwatch_alarm.md)<br/>Compile Bedrock prompt
    L->>Bedrock: converse(modelId, messages)
    Bedrock-->>L: Return AI Incident Analysis Report
    L->>Logs: Print/log Analysis Report
    Note over L: Parse confidence score from Bedrock report<br/>Calculate execution duration
    L->>DDB: put_item(db_record)
    Note over L,DDB: Storage failure is non-blocking
    DDB-->>L: Acknowledge write
    L-->>EB: Return 200 Success Response
```

---

## 🧠 Why Persistent Storage Improves Operational Intelligence

Saving structured incident histories provides critical enterprise benefits:

1. **Post-Mortem Analysis & Auditing:**
   Infrastructure teams can trace what the system looked like at the exact millisecond an alarm triggered, separating short-lived network hiccups from permanent configuration issues.

2. **Trend Analysis & Prevention:**
   By querying historical logs, you can group incidents by `resource_id` or `alarm_name` (e.g. listing which instances fail CPU limits most often) to identify chronic, under-provisioned resources.

3. **Continuous Prompt Optimization:**
   Saved Bedrock reports can be reviewed by human operators to analyze accuracy, calculate average confidence scores, and optimize runbooks or fine-tune prompts over time.

4. **MTTR and Performance Analytics:**
   Tracking the `execution_duration_ms` alongside incident volumes helps teams measure the efficiency of AI-copilot integration and track the speed of automatic incident detection.
