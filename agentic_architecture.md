# AI Decision Support & Agentic Architecture - AI Cloud Operations Copilot

This document outlines the transition of the AI Copilot from an analytical engine into a structured remediation planning platform. It highlights how the AI generates options, integrates human approvals, and prepares for future autonomous GitOps execution safely.

---

## 🔁 End-to-End Decision Support Lifecycle

The sequence below traces how incidents are parsed, planned by the AI, reviewed by humans, and updated in storage:

```mermaid
sequenceDiagram
    autonumber
    participant EB as EventBridge
    participant L as Lambda Function
    participant Bedrock as Amazon Bedrock
    participant Planner as planner.py
    participant DDB as DynamoDB (CloudOpsIncidents)
    participant Operator as Human Operator (approval.py)
    participant CICD as CI/CD Pipeline (GitOps)

    EB->>L: Invoke Lambda
    Note over L: Parsed & enriched context compiled
    L->>Bedrock: converse() with planning template
    Bedrock-->>L: Return Markdown report + JSON plan
    L->>Planner: parse_remediation_plan()
    Planner-->>L: Return RemediationPlan dataclass
    L->>DDB: save_incident() with status='Pending'
    Note over L,DDB: Initial state is Pending
    L-->>EB: Return 200 Response

    Note over Operator: Review incident & planner_output map in database
    Operator->>DDB: update_approval_status(status='Approved')
    DDB-->>Operator: Acknowledge approval

    Note over Operator: Apply GitOps config changes in Repository
    CICD->>DDB: update_approval_status(status='Executed')
    DDB-->>CICD: Acknowledge execution
```

---

## 🏗️ Planner Architecture

The Remediation Planner ([planner.py](file:///c:/Users/rahul/Documents/ai-cloud-ops-copilot/planner.py)) acts as a translator between free-form AI evaluations and structured database attributes.

1. **Prompt Specifications:** Bedrock is instructed to generate candidate recommendations using strict JSON syntax enclosed by distinct tokens (`=== STRUCTURED REMEDIATION PLAN ===`).
2. **Boundary Extraction:** The parser runs a regex to locate delimiters, splits off raw text, and deserializes the isolated JSON string.
3. **Type-Safe Validation:** Candidate options are validated and mapped to Python dataclasses (`CandidateAction` and `RemediationPlan`).
4. **Fallback Safety Gates:** If the LLM output is malformed, the system intercepts the exception and constructs a default manual review plan, guaranteeing non-blocking executions.

---

## 🔄 Approval Workflow Lifecycle States

We track remediation approvals through four explicit states:

```mermaid
stateDiagram-v2
    [*] --> Pending : Incident stored
    Pending --> Approved : Operator clicks 'Approve'
    Pending --> Rejected : Operator clicks 'Reject'
    Approved --> Executed : CI/CD GitOps workflow completes
    Rejected --> [*]
    Executed --> [*]
```

- **`Pending`:** The initial state. The AI has suggested remediation candidates. The alert is logged and awaiting human analysis.
- **`Approved`:** The operations engineer reviews the candidates, selects an action ID, and signs off.
- **`Rejected`:** The engineer declines the proposed actions. This terminates the workflow.
- **`Executed`:** The GitOps pipeline applies the config change to AWS and updates the database via API call.

---

## 🔒 Human-in-the-Loop Rationale & Safety Considerations

Automating remediation in live production systems presents high operational risks. Our Human-in-the-Loop (HITL) gate mitigates these risks:

1. **Circuit Breakers Against Hallucinations:**
   AI models can occasionally generate invalid configs. Keeping the human as the final gate ensures these recommendations are vetted before impacting AWS.

2. **GitOps & Auditability Compliance:**
   Direct execution by AI on AWS APIs creates infrastructure drift. By directing remediation through Git commits, all configurations are documented, version-controlled, and audited.

3. **Risk-Classified Routing:**
   - **Low Risk** (e.g. log rotation configurations, minor CPU alert ASG scaling): Safe to evaluate quickly.
   - **Medium/High Risk** (e.g. changing DB instance types, modifying security groups): Requires deep operator checking.

---

## 🤖 Future Autonomous GitOps Roadmap

When confidence thresholds are verified, the copilot can be updated to trigger automated config updates:

1. **Autonomous Trigger Conditions:**
   If selected candidate has a **confidence score > 95%**, a **Low Risk** rating, and the alarm matches a known runbook pattern.

2. **Automated Pull Requests:**
   Instead of human manual changes, the Lambda can checkout the configurations repository, create a git branch, modify the variables file (e.g., changing desired count from 2 to 4), and open a Pull Request.

3. **Pipeline Gates:**
   Engineers only review and merge the PR. The merge triggers GitHub Actions to run `terraform apply` and execute status transitions.
