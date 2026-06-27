# AI Cloud Operations Copilot - Demo Video Script

A structured 5–10 minute script and visual guide for demonstrating the Copilot's features, infrastructure, and interactive consoles to recruiters and portfolio reviewers.

---

## ⏱️ Video Breakdown

| Timestamp | Section | Visual Focus | Narrative Focus |
| --- | --- | --- | --- |
| **0:00 - 1:00** | **1. Introduction** | Headshot or Dashboard Home | The problem of alert fatigue. Copilot overview. |
| **1:00 - 2:30** | **2. Tech Stack & IaC** | VS Code (Terraform & CI Yaml) | Serverless pipeline design. HCL module configurations. |
| **2:30 - 4:30** | **3. Incident Trigger** | Terminal (CLI) / AWS Console | Triggering alarms and compiling prompt history. |
| **4:30 - 7:30** | **4. Dashboard Review** | Web Browser (React console) | Interacting with plans and updating DynamoDB states. |
| **7:30 - 9:00** | **5. Pipelines & Recap** | GitHub Actions Console | Automated validations and safety. |

---

## 🎙️ Step-by-Step Script

### Section 1: Introduction (1 Minute)
- **Visual:** Show the React Operations Console running in dark mode.
- **Narrative:**
  > "Hello everyone! Today I am demonstrating the **AI Cloud Operations Copilot**—an event-driven decision support system designed to eliminate SRE alert fatigue.
  > Instead of dealing with raw log payloads, the Copilot intercepts events, enriches them with real-time AWS API context, compares them against history in DynamoDB, and prompts Bedrock to build GitOps-ready remediation plans.
  > Let's look at the codebase and see how it works under the hood."

### Section 2: Codebase & Infrastructure (1.5 Minutes)
- **Visual:** Open VS Code. Show [lambda_function.py](file:///c:/Users/rahul/Documents/ai-cloud-ops-copilot/lambda_function.py) and [infrastructure/terraform/main.tf](file:///c:/Users/rahul/Documents/ai-cloud-ops-copilot/infrastructure/terraform/main.tf).
- **Narrative:**
  > "Our infrastructure is managed entirely with **Terraform**. We define modular components for IAM permissions, DynamoDB tables, Lambdas, and EventBridge triggers.
  > During deployment, Terraform automatically bundles only our core Python modules and runbooks into a clean `lambda.zip` using the `archive_file` resource, keeping build artifacts lightweight.
  > Let's run a simulation to see the analysis pipeline execute."

### Section 3: Live Incident Simulation (2 Minutes)
- **Visual:** Open terminal and run `python analyze.py incidents/high_cpu.json`.
- **Narrative:**
  > "I will trigger our local analysis CLI with a sample High CPU alarm event.
  > The script parses the event, queries EC2 APIs to discover that the target server is a `t3.medium` instance inside our production VPC, queries history to find identical alerts from two days ago, loads our runbook, and calls Bedrock's Nova Lite model.
  > Here is the output report: a complete root cause breakdown, historical comparisons, and a structured remediation plan."

### Section 4: Operations Console Walkthrough (3 Minutes)
- **Visual:** Switch to browser. Open React Console on `localhost:3000`. Click the CPU alarm in the sidebar.
- **Narrative:**
  > "Now let's review the **React Operations Console**. This is a custom-built, dark-themed glassmorphism interface.
  > In the sidebar, we see our active incident log. Selecting the CPU alarm loads its details: the 9-section AI report, enriched server tags, and past database metrics.
  > On the **Remediation Planner** tab, we see candidate actions. The AI recommends scaling out our capacity. Let's select `scale_out_asg`.
  > I will sign off as `Lead SRE` and approve the configuration change. Notice that when I click 'Approve', it sends an update request, transitioning the state in DynamoDB to `Approved` instantly."

### Section 5: Pipeline & Conclusion (1.5 Minutes)
- **Visual:** Show GitHub repository and Actions logs displaying Ruff and Pytest passing.
- **Narrative:**
  > "All code is pushed to GitHub, where our CI pipeline runs Ruff linting, executes 18 Python unit tests using mocks, checks HCL formatting, and uploads the deployment ZIP.
  > By combining serverless AWS triggers, Bedrock intelligence, and GitOps approval console states, we built a robust decision support system that bridges automated alerts and human operations.
  > Thank you for watching!"
